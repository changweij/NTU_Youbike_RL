"""需求清單的入口：需求組產生的 CSV 從這裡進模擬器。

需求清單在模擬器外面產生，每一列是一位學生：某個時刻，想從某站騎到某站。
模擬器不產生需求，這裡也沒有隨機產生器。需求裡沒有座標，位置由環境設定查站點得到。

## CSV 格式

UTF-8（可以有 Excel 的 BOM），第一行一定是下面這行表頭，欄位順序固定：

    t_s,origin_sno,dest_sno,kind,patience_s

| 欄位 | 單位 | 意思 |
|---|---|---|
| t_s | 秒 | 學生出現的時刻，從第 0 天午夜起連續累計，不會在 86400 歸零。第 0 天 08:00 是 28800，第 1 天 08:00 是 115200。可以有小數。必須落在模擬設定的 [t0, t1] 裡（World 檢查）。 |
| origin_sno | 站號 | 想借車的站。從範圍外騎進來的人填 OUTSIDE。 |
| dest_sno | 站號 | 想還車的站。騎出範圍的人填 OUTSIDE。 |
| kind | | 只有舊規則（Config.riders = ON_WAY）用得到，預設規則不看，仍要填合法的值。借不到車時的應對類型：sequential 從最近的順路站一站一站試；wait 去最近的站，沒車就原地等 patience_s 秒，再一站一站試；app 直接去最近、app 顯示有車的順路站。 |
| patience_s | 秒 | 只有 wait 用得到，其他類型填 0。不能是負數。 |

origin_sno、dest_sno 填的是學生「原本想」借、還的站，不是最後實際借、還的站。走去鄰站、滿站改還由模擬器模擬。
學生出現在起站，最後走到終站。從真正的起點走到起站、從終站走到真正的目的地，都不在模擬裡，也不算成本。
起站和終站可以相同。這種學生幾乎都不會借車（騎車沒有意義），成本是 0；只有 app 型遇到起站沒車時，
會先走去別站借再騎回來。

範圍外進出的意思（兩端不能同時是 OUTSIDE）：

- origin_sno=OUTSIDE：學生出現時已經在騎車，位置是終站的 exit_xy（進入範圍的位置，環境設定決定）。
  他從範圍外借了一輛車（借車站記為 OUTSIDE，World.bikes_in 加 1），看 app 選離終站最近、有空位的站
  還車，再走到終站。所有站都滿時，模擬器丟 world.AllDocksFull（現實中幾乎不會發生，使用者
  2026-12-11 決定直接報錯）。kind 和 patience_s 用不到，但仍要填合法的值。
- dest_sno=OUTSIDE：學生和其他人一樣從起站找車（同樣的 kind，順路是朝起站的 exit_xy 算）。借到車就
  騎到 exit_xy，在那裡離開範圍（還車站記為 OUTSIDE，World.bikes_out 加 1），之後不再走路。
  一路都借不到車，就走到 exit_xy（台大沒有放棄）。

讀和寫都要給 index：站號 → 站的編號。大環境用 sim.ntu.stations_by_sno()。
讀進來後依 t_s 排序；同一秒的學生保持檔案裡的順序。空行會略過。任何一列格式不對，
load_csv 丟 ValueError，訊息寫出行號（表頭是第 1 行）和欄位名。

範例：

    t_s,origin_sno,dest_sno,kind,patience_s
    28800,500101001,500101022,app,0
    28860,OUTSIDE,500101022,sequential,0
    115230,500101022,OUTSIDE,wait,180
"""
from __future__ import annotations

import csv
import math

from .world import APP, OUTSIDE, SEQUENTIAL, WAIT, StudentSpec

COLUMNS = ("t_s", "origin_sno", "dest_sno", "kind", "patience_s")
OUTSIDE_SNO = "OUTSIDE"
_KINDS = (SEQUENTIAL, WAIT, APP)


def empty():
    """沒有任何學生的需求清單。需求模型完成前，模擬器用這個跑。"""
    return []


def load_csv(path, index):
    """讀需求 CSV，用 index（站號 → 站的編號）換成站的編號，回傳依出現時刻排序的 StudentSpec 串列。"""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None or tuple(h.strip() for h in header) != COLUMNS:
            raise ValueError(f"{path}: line 1: header must be {','.join(COLUMNS)}")
        specs = [_parse(row, index, f"{path}: line {reader.line_num}") for row in reader if row]
    return sorted(specs, key=lambda s: s.t)


def save_csv(specs, path, index):
    """把 StudentSpec 串列寫成同樣格式的 CSV（load_csv 的反向）。"""
    sno = {i: s for s, i in index.items()} | {OUTSIDE: OUTSIDE_SNO}
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for s in specs:
            w.writerow((s.t, sno[s.origin], sno[s.dest], s.kind, s.patience_s))


def _parse(row, index, where):
    if len(row) != len(COLUMNS):
        raise ValueError(f"{where}: expected {len(COLUMNS)} fields, got {len(row)}")
    f = dict(zip(COLUMNS, (x.strip() for x in row)))
    if f["kind"] not in _KINDS:
        raise ValueError(f"{where}: kind: must be one of {', '.join(_KINDS)}, got {f['kind']!r}")
    origin, dest = _station(f, "origin_sno", index, where), _station(f, "dest_sno", index, where)
    if origin == dest == OUTSIDE:
        raise ValueError(f"{where}: origin_sno, dest_sno: cannot both be {OUTSIDE_SNO}")
    return StudentSpec(t=_num(f, "t_s", where), origin=origin, dest=dest,
                       kind=f["kind"], patience_s=_num(f, "patience_s", where))


def _num(f, name, where):
    try:
        x = float(f[name])
    except ValueError:
        raise ValueError(f"{where}: {name}: not a number: {f[name]!r}") from None
    if not (math.isfinite(x) and x >= 0):
        raise ValueError(f"{where}: {name}: must be finite and >= 0, got {f[name]}")
    return x


def _station(f, name, index, where):
    if f[name] == OUTSIDE_SNO:
        return OUTSIDE
    if f[name] not in index:
        raise ValueError(f"{where}: {name}: unknown station {f[name]!r}")
    return index[f[name]]
