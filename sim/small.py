"""小環境：3 個站、6 個路口、1 台貨車、07:00–09:00，需求固定（不隨機）。

站點和需求都是虛構的。宿舍區有兩個很近的站（D1、D2），教學區一個站（C）。
早上有兩波下課人潮從宿舍往教學區，宿舍區的車會被借光，教學區的車會堆積。

    n3 C (75, 800)
   /  |  \\
 n4   n2  n5        n4 (-100, 400)  n2 (75, 400)  n5 (250, 400)
   \\ / \\ /
   n0    n1         n0 D1 (0, 0)    n1 D2 (150, 0)
"""
from __future__ import annotations

import math

from .world import (APP, SEQUENTIAL, WAIT, Config, Edge, Station, StudentSpec,
                    VehicleStart, VehicleType)

H = 3600

NODES = ((0, 0), (150, 0), (75, 400), (75, 800), (-100, 400), (250, 400))
_PAIRS = ((0, 1), (0, 2), (1, 2), (2, 3), (0, 4), (4, 3), (1, 5), (5, 3))
EDGES = tuple(Edge(u, v, round(math.dist(NODES[u], NODES[v]), 1)) for u, v in _PAIRS)
STATIONS = (
    Station("D1", (0, 0), 0, 5),
    Station("D2", (150, 0), 1, 5),
    Station("C", (75, 800), 3, 10),
)
TRUCK = VehicleType("truck", capacity=5, speed_mps=5.0, load_fixed_s=60.0, load_per_bike_s=15.0)


def config(**overrides):
    base = dict(
        nodes=NODES, edges=EDGES, stations=STATIONS, bikes0=(3, 2, 2),
        vehicle_types=(TRUCK,), vehicles=(VehicleStart("truck", 3, 0),),
        t0=7 * H, t1=9 * H,
    )
    base.update(overrides)
    return Config(**base)


def demand():
    """兩波人潮：07:40–07:50、08:40–08:50 各 12 人從宿舍往教學區；其餘時間每 15 分鐘 1 人。

    應對類型依序輪流：一站一站試、先等再走、看 app，比例 1:1:1。先等再走的耐心是 180 秒。
    """
    kinds = (SEQUENTIAL, WAIT, APP)
    times = []
    for start in (7 * H + 40 * 60, 8 * H + 40 * 60):
        times += [start + 50 * k for k in range(12)]
    times += [7 * H + 15 * 60 * k for k in range(8) if not (2 <= k <= 3 or 6 <= k <= 7)]
    out = []
    for n, t in enumerate(sorted(times)):
        ox = (-40, 20, 80, 160, 200)[n % 5]
        dx = (40, 75, 110)[n % 3]
        out.append(StudentSpec(t=float(t), origin=(ox, -30), dest=(dx, 850),
                               kind=kinds[n % 3], patience_s=180.0))
    return out
