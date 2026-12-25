"""台大大環境的設定：79 站、OSM 真實路網、4 台貨車、24 小時。

路網、站點和初始車數由 tools/build_ntu.py 產生，存在 sim/data/；這裡只讀那兩份 JSON，
執行時不需要 data/。需求模型還沒好，目前用空的需求清單：World(ntu.config(), [])。

站的順序照 sno 排序，stations_by_sno() 給 sno → 站的編號。

超參數、預設值與來源：
- n_trucks = 4、truck_capacity = 14：大環境設定（2026-12-11）。
- truck_speed_mps = 5.5：校內速限 20 km/h（約 5.56 m/s）。校外道路也用同一個速度，是簡化。
- load_fixed_s = 60：沿用小環境（sim/small.py）的猜測值，沒有實測根據。
- load_per_bike_s = 10：使用者 2026-12-11 指定。
- start_nodes = None：所有貨車空車從捷運公館站(2號出口) 的停靠節點出發（暫定）。
  給定時是每台貨車的出發節點，長度要等於 n_trucks。
- t0 = 0、t1 = 86400：一天 24 小時連續時間，秒。
- bikes_date = "2025-05-13"：初始車數取這天 00:00 前 2 小時內最後一筆快照（週二，79 站都有資料）；
  2 小時內沒有快照的站補成半滿，見 JSON 的 filled。t0 改成別的時刻時，初始車數不會跟著變。
- 其他（走路、騎車速度、繞路係數等）照 Config 的預設，可以用 overrides 改。
- exit_margin_m = 400：進出範圍的位置。每站的 exit_xy 是該站往外框（79 站外框再加這個距離，和
  tools/build_ntu.py 的路網外框相同）最近的一邊的垂直投影。這是假設，沒有資料根據。
- 路網規則（哪些路能開、單行、接站）見 tools/build_ntu.py。不介入調度的站 node 是 None
  （raw/no_truck_stations.csv，暫定，待使用者確認）。
"""
from __future__ import annotations

import json
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from .geo import LAT0, LON0
from .world import Config, Edge, Station, VehicleStart, VehicleType

DATA = Path(__file__).resolve().parent / "data"
START_SNO = "500101022"   # 捷運公館站(2號出口)


@lru_cache(maxsize=None)
def _network():
    net = json.loads((DATA / "ntu_network.json").read_text(encoding="utf-8"))
    if (net["frame"]["lat0"], net["frame"]["lon0"]) != (LAT0, LON0):
        raise ValueError("ntu_network.json 的座標原點和 sim/geo.py 不同，請重跑 tools/build_ntu.py")
    nodes = tuple(tuple(p) for p in net["nodes"])
    edges = tuple(Edge(u, v, length, oneway=ow) for u, v, length, ow, _ in net["edges"])
    stations = tuple(Station(s["name"], (s["x"], s["y"]), s["node"], s["capacity"])
                     for s in net["stations"])
    return nodes, edges, stations, tuple(s["sno"] for s in net["stations"])


@lru_cache(maxsize=None)
def _stations(exit_margin_m):
    """79 站，補上 exit_xy：外框最近一邊的垂直投影。"""
    stations = _network()[2]
    xs, ys = zip(*(st.xy for st in stations))
    x0, x1 = min(xs) - exit_margin_m, max(xs) + exit_margin_m
    y0, y1 = min(ys) - exit_margin_m, max(ys) + exit_margin_m

    def exit_xy(x, y):
        return min((x - x0, (x0, y)), (x1 - x, (x1, y)), (y - y0, (x, y0)), (y1 - y, (x, y1)),
                   key=lambda side: side[0])[1]
    return tuple(replace(st, exit_xy=exit_xy(*st.xy)) for st in stations)


@lru_cache(maxsize=None)
def _bikes0(date):
    d = json.loads((DATA / f"ntu_bikes0_{date}.json").read_text(encoding="utf-8"))
    return tuple(d["bikes"][sno] for sno in _network()[3])


def stations_by_sno():
    return {sno: i for i, sno in enumerate(_network()[3])}


def config(n_trucks=4, truck_capacity=14, truck_speed_mps=5.5, load_fixed_s=60.0,
           load_per_bike_s=10.0, start_nodes=None, t0=0.0, t1=86400.0,
           bikes_date="2025-05-13",
           exit_margin_m=400.0, **overrides) -> Config:
    nodes, edges, _, _ = _network()
    stations = _stations(exit_margin_m)
    if start_nodes is None:
        start_nodes = [stations[stations_by_sno()[START_SNO]].node] * n_trucks
    if len(start_nodes) != n_trucks:
        raise ValueError("start_nodes 的長度要等於 n_trucks")
    truck = VehicleType("truck", truck_capacity, truck_speed_mps, load_fixed_s, load_per_bike_s)
    base = dict(nodes=nodes, edges=edges, stations=stations, bikes0=_bikes0(bikes_date),
                vehicle_types=(truck,), vehicles=tuple(VehicleStart("truck", n) for n in start_nodes),
                t0=t0, t1=t1)
    base.update(overrides)
    return Config(**base)
