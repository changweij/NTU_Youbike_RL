"""需求清單的入口：需求組產生的 CSV 從這裡進模擬器。

需求清單在模擬器外面產生，每一列是一位學生。模擬器不產生需求，這裡也沒有隨機產生器。

## CSV 格式

UTF-8（可以有 Excel 的 BOM），第一行一定是下面這行表頭，欄位順序固定：

    t_s,origin_lat,origin_lon,dest_lat,dest_lon,kind,patience_s,from_outside,to_outside

| 欄位 | 單位 | 意思 |
|---|---|---|
| t_s | 秒 | 學生出現的時刻，從第 0 天午夜起連續累計，不會在 86400 歸零。第 0 天 08:00 是 28800，第 1 天 08:00 是 115200。可以有小數。必須落在模擬設定的 [t0, t1] 裡（World 檢查）。 |
| origin_lat, origin_lon | 度（WGS84） | 起點。用 sim.geo.to_xy 換成模擬器的公尺座標。 |
| dest_lat, dest_lon | 度（WGS84） | 終點。 |
| kind | | 借不到車時的應對類型：sequential 從最近的順路站一站一站試；wait 去最近的站，沒車就原地等 patience_s 秒，再一站一站試；app 直接去最近、app 顯示有車的順路站。 |
| patience_s | 秒 | 只有 wait 用得到，其他類型填 0。不能是負數。 |
| from_outside | 0 或 1 | 1：從範圍外騎車進來。 |
| to_outside | 0 或 1 | 1：騎出範圍。from_outside 和 to_outside 不能同時是 1。 |

範圍外進出的意思：

- from_outside=1：origin 是學生騎著車進入範圍的位置（例如橋頭、路口），不是校外的真正起點。
  學生出現時已經在騎車：他從範圍外借了一輛車（借車站記為 OUTSIDE，World.bikes_in 加 1），
  看 app 選離 dest 最近、有空位的站，從 origin 騎過去還車，再走到 dest。所有站都滿時，模擬器
  丟 world.AllDocksFull（現實中幾乎不會發生，使用者 2026-12-11 決定直接報錯）。kind 和 patience_s 用不到，但仍要填合法的值。
- to_outside=1：dest 是學生騎著車離開範圍的位置，不是校外的真正終點。學生和其他人一樣從 origin
  找車（同樣的 kind，順路是朝 dest 算）。借到車就從借車站騎到 dest，在那裡離開範圍（還車站記為
  OUTSIDE，World.bikes_out 加 1），之後不再走路。一路都借不到車，就走到 dest（台大沒有放棄）。
- 兩個都是 0：起點和終點都在範圍內。

讀進來後依 t_s 排序；同一秒的學生保持檔案裡的順序。空行會略過。任何一列格式不對，
load_csv 丟 ValueError，訊息寫出行號（表頭是第 1 行）和欄位名。

範例：

    t_s,origin_lat,origin_lon,dest_lat,dest_lon,kind,patience_s,from_outside,to_outside
    28800,25.0190,121.5395,25.0170,121.5370,app,0,0,0
    28860,25.0130,121.5410,25.0175,121.5380,sequential,0,1,0
    115230,25.0175,121.5380,25.0110,121.5340,wait,180,0,1
"""
from __future__ import annotations

import csv
import math

from .geo import to_latlon, to_xy
from .world import APP, SEQUENTIAL, WAIT, StudentSpec

COLUMNS = ("t_s", "origin_lat", "origin_lon", "dest_lat", "dest_lon", "kind", "patience_s",
           "from_outside", "to_outside")
_KINDS = (SEQUENTIAL, WAIT, APP)


def empty():
    """沒有任何學生的需求清單。需求模型完成前，模擬器用這個跑。"""
    return []


def load_csv(path):
    """讀需求 CSV，回傳依出現時刻排序的 StudentSpec 串列。"""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None or tuple(h.strip() for h in header) != COLUMNS:
            raise ValueError(f"{path}: line 1: header must be {','.join(COLUMNS)}")
        specs = [_parse(row, f"{path}: line {reader.line_num}") for row in reader if row]
    return sorted(specs, key=lambda s: s.t)


def save_csv(specs, path):
    """把 StudentSpec 串列寫成同樣格式的 CSV（load_csv 的反向）。"""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for s in specs:
            w.writerow((s.t, *to_latlon(*s.origin), *to_latlon(*s.dest), s.kind, s.patience_s,
                        int(s.from_outside), int(s.to_outside)))


def _parse(row, where):
    if len(row) != len(COLUMNS):
        raise ValueError(f"{where}: expected {len(COLUMNS)} fields, got {len(row)}")
    f = dict(zip(COLUMNS, (x.strip() for x in row)))
    if f["kind"] not in _KINDS:
        raise ValueError(f"{where}: kind: must be one of {', '.join(_KINDS)}, got {f['kind']!r}")
    fo, to = _flag(f, "from_outside", where), _flag(f, "to_outside", where)
    if fo and to:
        raise ValueError(f"{where}: from_outside, to_outside: cannot both be 1")
    return StudentSpec(
        t=_num(f, "t_s", where, 0.0),
        origin=to_xy(_num(f, "origin_lat", where, -90.0, 90.0), _num(f, "origin_lon", where, -180.0, 180.0)),
        dest=to_xy(_num(f, "dest_lat", where, -90.0, 90.0), _num(f, "dest_lon", where, -180.0, 180.0)),
        kind=f["kind"], patience_s=_num(f, "patience_s", where, 0.0),
        from_outside=fo, to_outside=to)


def _num(f, name, where, lo=-math.inf, hi=math.inf):
    try:
        x = float(f[name])
    except ValueError:
        raise ValueError(f"{where}: {name}: not a number: {f[name]!r}") from None
    if not (math.isfinite(x) and lo <= x <= hi):
        raise ValueError(f"{where}: {name}: {f[name]} is not in [{lo}, {hi}]")
    return x


def _flag(f, name, where):
    if f[name] not in ("0", "1"):
        raise ValueError(f"{where}: {name}: must be 0 or 1, got {f[name]!r}")
    return f[name] == "1"
