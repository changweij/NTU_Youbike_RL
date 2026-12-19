"""台大大環境設定（sim/ntu.py）的檢查。

用 pytest 跑，或沒有 pytest 時：python3 -m sim.tests.test_ntu
"""
from __future__ import annotations

import csv
from pathlib import Path

from sim import control, ntu
from sim.world import World

NO_TRUCK = Path(__file__).resolve().parents[2] / "raw" / "no_truck_stations.csv"


def reach(cfg, start, backward=False):
    """照單行道方向（backward 時反過來）從 start 開得到的節點。"""
    nbr = [[] for _ in cfg.nodes]
    for ed in cfg.edges:
        u, v = (ed.v, ed.u) if backward else (ed.u, ed.v)
        nbr[u].append(v)
        if not ed.oneway:
            nbr[v].append(u)
    seen, stack = {start}, [start]
    while stack:
        for m in nbr[stack.pop()]:
            if m not in seen:
                seen.add(m)
                stack.append(m)
    return seen


def run_checked(world, policy):
    """一邊跑一邊檢查總車數不變、站和貨車的車數在範圍內。"""
    total = world.total_bikes()
    while True:
        ready = world.advance()
        assert world.total_bikes() == total, "車數不守恆"
        for s, st in enumerate(world.cfg.stations):
            assert 0 <= world.bikes[s] <= st.capacity
        for v in world.vehicles:
            assert 0 <= v.load <= v.vtype.capacity
        if not ready:
            return world
        for i in ready:
            world.command(i, policy(world, i))


def test_79_stations():
    cfg = ntu.config()
    assert len(cfg.stations) == 79
    assert len(ntu.stations_by_sno()) == 79


def test_no_truck_stations_have_no_node():
    no_truck = {r["sno"] for r in csv.DictReader(open(NO_TRUCK, encoding="utf-8-sig"))}
    cfg = ntu.config()
    idx = ntu.stations_by_sno()
    assert no_truck <= set(idx)
    for sno, s in idx.items():
        node = cfg.stations[s].node
        if sno in no_truck:
            assert node is None, sno
        else:
            assert isinstance(node, int) and 0 <= node < len(cfg.nodes), sno


def test_every_node_reachable_from_trucks_and_back():
    cfg = ntu.config()
    every = set(range(len(cfg.nodes)))
    served = {st.node for st in cfg.stations if st.node is not None}
    assert len(served) >= 60
    for v in cfg.vehicles:
        assert reach(cfg, v.node) == every
        assert reach(cfg, v.node, backward=True) == every


def test_exit_xy_on_nearest_side_of_frame():
    # 往最近的一邊垂直投影：只動一個座標，落在 79 站外框外 400 m 的框上，而且沒有更近的邊。
    sts = ntu.config().stations
    xs, ys = zip(*(st.xy for st in sts))
    sides = ((0, min(xs) - 400), (0, max(xs) + 400), (1, min(ys) - 400), (1, max(ys) + 400))
    for st in sts:
        moved = [k for k in (0, 1) if st.exit_xy[k] != st.xy[k]]
        assert len(moved) == 1 and (moved[0], st.exit_xy[moved[0]]) in sides, st.name
        assert abs(st.exit_xy[moved[0]] - st.xy[moved[0]]) == min(abs(st.xy[k] - v) for k, v in sides), st.name


def test_bikes0_within_docks():
    cfg = ntu.config()
    assert all(0 <= b <= st.capacity for b, st in zip(cfg.bikes0, cfg.stations))
    assert sum(cfg.bikes0) <= sum(st.capacity for st in cfg.stations)


def test_default_trucks():
    cfg = ntu.config()
    start = cfg.stations[ntu.stations_by_sno()["500101022"]].node
    assert [(v.node, v.load) for v in cfg.vehicles] == [(start, 0)] * 4
    assert cfg.vehicle_types[0].capacity == 14 and (cfg.t0, cfg.t1) == (0.0, 86400.0)
    try:
        ntu.config(n_trucks=2, start_nodes=[start])
    except ValueError:
        pass
    else:
        raise AssertionError("start_nodes 長度不對應該丟 ValueError")


def test_24h_wait_only():
    w = run_checked(World(ntu.config(), []), control.no_dispatch)
    assert w.done and w.t >= 86400.0
    assert tuple(w.bikes) == w.cfg.bikes0


def test_24h_simple_rule():
    w = run_checked(World(ntu.config(), []), control.simple_rule)
    assert w.done
    assert all(v.meters > 0 and v.moved > 0 for v in w.vehicles), "貨車都應該有開車、搬車"
    for s, st in enumerate(w.cfg.stations):
        if st.node is None:
            assert w.bikes[s] == w.cfg.bikes0[s], "沒有需求時，貨車不能動到不介入調度的站"


if __name__ == "__main__":
    import sys
    import time
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            t = time.time()
            try:
                fn()
                print("PASS", name, f"{time.time() - t:.1f}s")
            except Exception as ex:  # noqa: BLE001
                fails += 1
                print("FAIL", name, repr(ex))
    sys.exit(1 if fails else 0)
