"""從 OSM 與 YouBike 資料產生台大大環境的路網、站點與初始車數。

用法（在 repo 根目錄）：python3 tools/build_ntu.py [--date 2025-05-13]

輸出（要 commit，模擬時只讀這兩份）：
- sim/data/ntu_network.json：座標原點、節點 [[x,y]]、路段 [[u,v,公尺,單行,highway]]、79 站
- sim/data/ntu_bikes0_<date>.json：當天 00:00 每站的初始車數

規則（2026-12-11 決定；標「未確認」的是 Claude 補的細節）：
- 貨車能走的 highway：見 DRIVABLE。access=no、motor_vehicle=no、motorcar=no 不能走；
  private、destination 照樣能走（校內服務道路這樣標，貨車現在也開進去）。area=yes 不算路。
  未確認：標籤衝突時取最具體的（motorcar > motor_vehicle > vehicle > access），
  所以 access=no 加 motor_vehicle=yes 能走。
- oneway=yes/1/true 是 u→v，-1 是反向，junction=roundabout 視為單行，其他都雙向。
- 只留 79 站外框加 400 m 內的路段，再只留最大的強連通分量（貨車從哪裡都開得回來）。
- 站點接到最近的路段上的點，離現有節點超過 5 m 就把路段切開。raw/no_truck_stations.csv 的站不接。
  未確認：快速道路、橋、隧道、layer 不是 0 的路段不接站（貨車不能停在高架或地下道上）。
- 把只連兩條路、單行方向一樣的節點合併掉；站點節點保留。未確認：highway 不同也不合併。
- 初始車數：t0 前 2 小時內最後一筆快照的 available_bikes，夾在 [0, 容量]；
  沒有快照的站用 round(容量/2)，並列在 filled。

只用標準函式庫和 numpy。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sim.geo import LAT0, LON0, to_xy  # noqa: E402

OSM_FILES = ("raw/osm/2ff56b03834f8d303c8a67b138e06b94060ec4f0.json",
             "raw/osm/f5b156b1d93ea165ea2c56fc9b1887bef08d1651.json")
DATA = "data/ntu_youbike_202405_202506/ntu_youbike_202405_202506"
NO_TRUCK = "raw/no_truck_stations.csv"
OUT = ROOT / "sim" / "data"

DRIVABLE = {"trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link",
            "tertiary", "tertiary_link", "unclassified", "residential", "living_street", "service"}
NO_SNAP_HW = {"trunk", "trunk_link"}
MARGIN_M = 400.0
SPLIT_M = 5.0          # 垂足離現有節點超過這個距離才切開路段
FAR_SNAP_M = 60.0      # 報告裡列出接站距離超過這個值的站
WINDOW_S = 24 * 3600   # 初始車數往前找快照的時間窗。快照存檔只在車數變化時才有新紀錄，空站常常好幾小時沒有新快照，所以往前找一整天
START_STATION = "500101022"   # 捷運公館站(2號出口)，sim/ntu.py 的預設出車點


# ---------- 讀 OSM ----------

def load_osm():
    """兩份 Overpass JSON 的聯集。回傳 {節點 id: (lat, lon)}、[way]（依 id 排序）、OSM 時間戳。"""
    nodes, ways, stamps = {}, {}, set()
    for f in OSM_FILES:
        d = json.load(open(ROOT / f, encoding="utf-8"))
        stamps.add(d["osm3s"]["timestamp_osm_base"])
        for e in d["elements"]:
            if e["type"] == "node":
                nodes[e["id"]] = (e["lat"], e["lon"])
            elif e["type"] == "way":
                ways[e["id"]] = e
    return nodes, [ways[k] for k in sorted(ways)], max(stamps)


def motor_allowed(tags):
    for k in ("motorcar", "motor_vehicle", "vehicle", "access"):
        if k in tags:
            return tags[k] != "no"
    return True


def direction(tags):
    """+1：照節點順序單行；-1：反向單行；0：雙向。"""
    ow = tags.get("oneway")
    if ow in ("yes", "1", "true"):
        return 1
    if ow == "-1":
        return -1
    if ow is None and tags.get("junction") == "roundabout":
        return 1
    return 0


def snappable(tags):
    return (tags["highway"] not in NO_SNAP_HW and "bridge" not in tags and "tunnel" not in tags
            and tags.get("layer", "0") == "0")


# ---------- 路段圖 ----------

def build_segments(nodes, ways, box):
    """每條 way 拆成相鄰兩點的小路段，只留兩端都在框內的。

    回傳 seg：{(a, b): (單行?, highway, 可接站?)}。單行時方向是 a→b；雙向時 a < b。
    先收集有向的弧（同一條弧出現在兩條 way 時，用 id 小的 way 的屬性），兩個方向都有就是雙向。
    """
    x0, x1, y0, y1 = box
    xy, arc = {}, {}
    stats = {"ways": 0, "motor_no": 0}
    for w in ways:
        t = w.get("tags", {})
        if t.get("highway") not in DRIVABLE or t.get("area") == "yes":
            continue
        if not motor_allowed(t):
            stats["motor_no"] += 1
            continue
        stats["ways"] += 1
        d = direction(t)
        ids = w["nodes"] if d >= 0 else w["nodes"][::-1]
        for a, b in zip(ids, ids[1:]):
            for n in (a, b):
                if n not in xy:
                    xy[n] = to_xy(*nodes[n])
            if a == b or not all(x0 <= xy[n][0] <= x1 and y0 <= xy[n][1] <= y1 for n in (a, b)):
                continue
            attrs = (t["highway"], snappable(t))
            arc.setdefault((a, b), attrs)
            if d == 0:
                arc.setdefault((b, a), attrs)
    seg = {}
    for (a, b), attrs in arc.items():
        if (b, a) not in arc:
            seg[(a, b)] = (True, *attrs)
        elif a < b:
            seg[(a, b)] = (False, *attrs)
    used = {n for ab in seg for n in ab}
    return {n: xy[n] for n in used}, seg, stats


def arcs(seg):
    out = {}
    for (a, b), (ow, _, _) in seg.items():
        out.setdefault(a, []).append(b)
        out.setdefault(b, [])
        if not ow:
            out[b].append(a)
    return out


def largest_scc(seg):
    """Kosaraju（不用遞迴）。回傳最大強連通分量的節點集合。"""
    fwd = arcs(seg)
    rev = {n: [] for n in fwd}
    for a, bs in fwd.items():
        for b in bs:
            rev[b].append(a)
    order, seen = [], set()
    for s in sorted(fwd):
        if s in seen:
            continue
        seen.add(s)
        stack = [(s, iter(fwd[s]))]
        while stack:
            n, it = stack[-1]
            for m in it:
                if m not in seen:
                    seen.add(m)
                    stack.append((m, iter(fwd[m])))
                    break
            else:
                stack.pop()
                order.append(n)
    comp, best = set(), set()
    for s in reversed(order):
        if s in comp:
            continue
        cur, stack = {s}, [s]
        while stack:
            n = stack.pop()
            for m in rev[n]:
                if m not in comp and m not in cur:
                    cur.add(m)
                    stack.append(m)
        comp |= cur
        if len(cur) > len(best):
            best = cur
    return best


# ---------- 接站 ----------

def snap(stations, xy, seg):
    """依 sno 順序把站接到最近的可接站路段上。回傳 {sno: 節點 key}，xy、seg 原地更新。"""
    out = {}
    for st in stations:
        keys = [k for k, v in seg.items() if v[2]]
        A = np.array([xy[a] for a, _ in keys])
        B = np.array([xy[b] for _, b in keys])
        p = np.array(st["xy"])
        AB = B - A
        L2 = np.maximum((AB ** 2).sum(1), 1e-12)
        t = np.clip(((p - A) * AB).sum(1) / L2, 0.0, 1.0)
        F = A + t[:, None] * AB
        d = np.hypot(*(F - p).T)
        i = int(np.argmin(d))
        a, b = keys[i]
        foot = tuple(F[i])
        da, db = math.dist(foot, xy[a]), math.dist(foot, xy[b])
        if min(da, db) <= SPLIT_M:
            out[st["sno"]] = a if da <= db else b
            continue
        n = ("snap", st["sno"])
        xy[n] = foot
        attrs = seg.pop((a, b))
        seg[(a, n)] = attrs
        seg[(n, b)] = attrs
        out[st["sno"]] = n
    return out


# ---------- 合併只連兩條路的節點 ----------

def contract(xy, seg, keep):
    """回傳 [(u, v, 長度, 單行, highway)]，u、v 是保留下來的節點 key。單行時方向是 u→v。"""
    inc = {}
    for ab in seg:
        for n in ab:
            inc.setdefault(n, []).append(ab)

    def through(n):
        """n 能不能被合併掉：剛好兩條路、通往兩個不同的點、單行與 highway 一樣、單行時方向接得起來。"""
        if n in keep or len(inc[n]) != 2:
            return False
        (a1, b1), (a2, b2) = inc[n]
        s1, s2 = seg[(a1, b1)], seg[(a2, b2)]
        o1 = b1 if a1 == n else a1
        o2 = b2 if a2 == n else a2
        if o1 == o2 or s1[0] != s2[0] or s1[1] != s2[1]:
            return False
        return not s1[0] or (b1 == n) != (b2 == n)

    ends = sorted((n for n in inc if not through(n)), key=str)
    edges, done = [], set()
    for k in ends:
        for ab in sorted(inc[k], key=str):
            if ab in done:
                continue
            ow, hw = seg[ab][0], seg[ab][1]
            forward = ab[0] == k
            length, cur, e = 0.0, k, ab
            while True:
                done.add(e)
                nxt = e[1] if e[0] == cur else e[0]
                length += math.dist(xy[cur], xy[nxt])
                cur = nxt
                if not through(cur):
                    break
                e = next(x for x in inc[cur] if x != e)
            if cur == k:
                continue          # 繞一圈回到原點的路段，對貨車沒有用
            u, v = (k, cur) if (forward or not ow) else (cur, k)
            edges.append((u, v, length, ow, hw))
    return edges


# ---------- 站點與初始車數 ----------

def load_stations():
    rows = list(csv.DictReader(open(ROOT / DATA / "stations.csv", encoding="utf-8-sig")))
    out = []
    for r in sorted(rows, key=lambda r: r["sno"]):
        lat, lon = float(r["latitude"]), float(r["longitude"])
        out.append({"sno": r["sno"], "name": r["station_name"], "scope": r["scope"],
                    "lat": lat, "lon": lon, "xy": to_xy(lat, lon),
                    "capacity": int(r["last_observed_capacity"])})
    return out


def initial_bikes(stations, date):
    t0 = dt.datetime.fromisoformat(date)
    lo = (t0 - dt.timedelta(seconds=WINDOW_S)).strftime("%Y-%m-%d %H:%M:%S")
    hi = t0.strftime("%Y-%m-%d %H:%M:%S")
    last = {}
    with gzip.open(ROOT / DATA / "snapshots.csv.gz", "rt", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            ts = r["snapshot_at"]
            if lo <= ts <= hi and (r["sno"] not in last or ts >= last[r["sno"]][0]):
                last[r["sno"]] = (ts, int(r["available_bikes"]))
    bikes, filled = {}, []
    for st in stations:
        cap = st["capacity"]
        if st["sno"] in last:
            bikes[st["sno"]] = min(max(last[st["sno"]][1], 0), cap)
        else:
            bikes[st["sno"]] = round(cap / 2)
            filled.append(st["sno"])
    return bikes, filled


# ---------- 輸出 ----------

def dump(obj, path):
    """排好 key 的 JSON，串列和字典每個元素一行，方便看 git diff。"""
    parts = []
    for k in sorted(obj):
        v = obj[k]
        if isinstance(v, list) and v:
            body = ",\n".join("  " + json.dumps(x, ensure_ascii=False, sort_keys=True) for x in v)
            parts.append(f'"{k}": [\n{body}\n]')
        elif isinstance(v, dict) and v:
            body = ",\n".join(f"  {json.dumps(kk)}: " + json.dumps(v[kk], ensure_ascii=False, sort_keys=True)
                              for kk in sorted(v))
            parts.append(f'"{k}": {{\n{body}\n}}')
        else:
            parts.append(f'"{k}": ' + json.dumps(v, ensure_ascii=False, sort_keys=True))
    path.write_text("{\n" + ",\n".join(parts) + "\n}\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2025-05-13", help="初始車數的日期，取當天 00:00 的狀態")
    args = ap.parse_args()

    stations = load_stations()
    no_truck = {r["sno"] for r in csv.DictReader(open(ROOT / NO_TRUCK, encoding="utf-8-sig"))}
    unknown = no_truck - {s["sno"] for s in stations}
    if unknown:
        raise SystemExit(f"no_truck_stations.csv 有不在 stations.csv 的站：{sorted(unknown)}")
    xs = [s["xy"][0] for s in stations]
    ys = [s["xy"][1] for s in stations]
    box = (min(xs) - MARGIN_M, max(xs) + MARGIN_M, min(ys) - MARGIN_M, max(ys) + MARGIN_M)

    osm_nodes, ways, stamp = load_osm()
    xy, seg, wstats = build_segments(osm_nodes, ways, box)
    n_clip, e_clip = len(xy), len(seg)
    scc = largest_scc(seg)
    seg = {ab: v for ab, v in seg.items() if ab[0] in scc and ab[1] in scc}
    xy = {n: p for n, p in xy.items() if n in scc}
    n_scc, e_scc = len(xy), len(seg)

    served = [s for s in stations if s["sno"] not in no_truck]
    node_of = snap(served, xy, seg)
    if START_STATION not in node_of:
        raise SystemExit(f"預設出車站 {START_STATION} 沒有接上路網")
    n_pre, e_pre = len(xy), len(seg)
    edges = contract(xy, seg, set(node_of.values()))

    used = sorted({n for u, v, *_ in edges for n in (u, v)},
                  key=lambda n: (round(xy[n][1], 1), round(xy[n][0], 1), str(n)))
    nid = {n: i for i, n in enumerate(used)}
    out_edges = []
    for u, v, length, ow, hw in edges:
        u, v = nid[u], nid[v]
        if not ow and u > v:
            u, v = v, u
        out_edges.append([u, v, round(length, 1), ow, hw])
    out_edges.sort()
    out_st = []
    for s in stations:
        n = node_of.get(s["sno"])
        out_st.append({"sno": s["sno"], "name": s["name"], "scope": s["scope"],
                       "lat": s["lat"], "lon": s["lon"],
                       "x": round(s["xy"][0], 1), "y": round(s["xy"][1], 1),
                       "node": None if n is None else nid[n], "capacity": s["capacity"],
                       "snap_m": None if n is None else round(math.dist(s["xy"], xy[n]), 1)})
    OUT.mkdir(parents=True, exist_ok=True)
    dump({"frame": {"lat0": LAT0, "lon0": LON0},
          "source": {"osm": list(OSM_FILES), "osm_base": stamp,
                     "license": "Road data (c) OpenStreetMap contributors, ODbL 1.0",
                     "stations": DATA + "/stations.csv", "no_truck": NO_TRUCK,
                     "builder": "tools/build_ntu.py"},
          "nodes": [[round(xy[n][0], 1), round(xy[n][1], 1)] for n in used],
          "edges": out_edges, "stations": out_st},
         OUT / "ntu_network.json")

    bikes, filled = initial_bikes(stations, args.date)
    if sum(bikes.values()) > sum(s["capacity"] for s in stations):
        raise SystemExit("初始車數超過總柱數")
    dump({"date": args.date, "t0": 0.0, "window_s": WINDOW_S, "bikes": bikes, "filled": filled},
         OUT / f"ntu_bikes0_{args.date}.json")

    # ---------- 報告 ----------
    cap = sum(s["capacity"] for s in stations)
    print(f"OSM：{len(ways)} 條 way，可行車 {wstats['ways']} 條（另有 {wstats['motor_no']} 條禁行機動車）；資料時間 {stamp}")
    print(f"框：x {box[0]:.0f}..{box[1]:.0f} m，y {box[2]:.0f}..{box[3]:.0f} m")
    print(f"切框後：{n_clip} 節點、{e_clip} 路段；最大強連通分量 {n_scc} 節點、{e_scc} 路段"
          f"（{n_scc / n_clip:.1%} 的節點）")
    print(f"接站後合併前：{n_pre} 節點、{e_pre} 路段；合併後：{len(used)} 節點、{len(out_edges)} 路段"
          f"（單行 {sum(e[3] for e in out_edges)}）")
    lens = sorted(e[2] for e in out_edges)
    print(f"路段長度：最短 {lens[0]} m，中位數 {lens[len(lens) // 2]} m，最長 {lens[-1]} m，"
          f"總長 {sum(lens) / 1000:.1f} km")
    shared = {}
    for s in out_st:
        if s["node"] is not None:
            shared.setdefault(s["node"], []).append(s["sno"])
    print(f"站：{len(stations)}；貨車服務 {len(served)}，不服務 {len(stations) - len(served)}；"
          f"共用節點的站 {sum(len(v) for v in shared.values() if len(v) > 1)} 個")
    snaps = sorted(s["snap_m"] for s in out_st if s["snap_m"] is not None)
    print(f"接站距離：中位數 {snaps[len(snaps) // 2]} m，最大 {snaps[-1]} m")
    for s in out_st:
        if s["snap_m"] is not None and s["snap_m"] > FAR_SNAP_M:
            print(f"  超過 {FAR_SNAP_M:.0f} m：{s['sno']} {s['name']} {s['snap_m']} m")
    total = sum(bikes.values())
    print(f"初始車數 {args.date} 00:00：{total} 輛 / {cap} 柱；補成半滿的站 {len(filled)} 個")
    for sno in filled:
        print(f"  補值：{sno} {next(s['name'] for s in stations if s['sno'] == sno)}")


if __name__ == "__main__":
    main()
