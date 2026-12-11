"""規格第 7 節的 6 項檢查，加上指令與觀測層的檢查。

用 pytest 跑，或沒有 pytest 時：python3 -m sim.tests.test_world
"""
from __future__ import annotations

import csv
import dataclasses
import os
import random
import tempfile

from sim import control, demand, geo, observe, small
from sim.world import (APP, OUTSIDE, AllDocksFull, SEQUENTIAL, WAIT, Config, Edge, Station, StudentSpec,
                       VehicleStart, VehicleType, World)


def random_policy(seed):
    """隨機但合法的指令，用來把世界推到各種狀態。"""
    rng = random.Random(seed)

    def policy(world, i):
        veh = world.vehicles[i]
        opts = [("EDGE", e) for e in world.adj[veh.node]]
        for s in world.stations_at(veh.node):
            opts += [("LOAD", s, k) for k in range(1, 6)] + [("UNLOAD", s, k) for k in range(1, 6)]
        opts.append(("WAIT", 30.0))
        return rng.choice(opts)
    return policy


def conserved(world):
    """車數守恆：初始站上車數 + 初始貨車載量 + 騎進來的 − 騎出去的。"""
    c = world.cfg
    start = sum(c.bikes0) + sum(v.load for v in c.vehicles)
    return world.total_bikes() == start + world.bikes_in - world.bikes_out


def in_bounds(world):
    return (all(0 <= world.bikes[s] <= st.capacity for s, st in enumerate(world.cfg.stations))
            and all(0 <= v.load <= v.vtype.capacity for v in world.vehicles))


def run_checked(world, policy):
    """一邊跑一邊檢查守恆、容量與時間不倒退。"""
    last_t = world.t
    while True:
        ready = world.advance()
        assert conserved(world), "車數不守恆"
        assert in_bounds(world), "站的車數或貨車載量超出範圍"
        assert world.t >= last_t, "時間倒退"
        last_t = world.t
        if not ready:
            return world
        for i in ready:
            world.command(i, policy(world, i))


def test_conservation_bounds_and_time():
    for seed in range(20):
        run_checked(World(small.config(), small.demand()), random_policy(seed))


def test_log_time_monotone():
    w = run_checked(World(small.config(), small.demand()), random_policy(1))
    ts = [e["t"] for e in w.log]
    assert ts == sorted(ts)


def test_reproducible():
    a = control.run(World(small.config(), small.demand()), random_policy(7))
    b = control.run(World(small.config(), small.demand()), random_policy(7))
    assert a.log == b.log


def test_all_students_done():
    for policy in (control.no_dispatch, control.simple_rule, random_policy(3)):
        w = control.run(World(small.config(), small.demand()), policy)
        assert all(s.state == "done" for s in w.students)
        assert w.done


# ---------- 手算的例子 ----------

def tiny(bikes0, students, caps=(2, 2)):
    """兩站相距 100 公尺：A (0,0)、B (100,0)。繞路係數 1、走路 1 m/s、騎車 4 m/s。"""
    cfg = Config(
        nodes=((0, 0), (100, 0)), edges=(Edge(0, 1, 100.0),),
        stations=(Station("A", (0, 0), 0, caps[0]), Station("B", (100, 0), 1, caps[1])),
        bikes0=bikes0,
        vehicle_types=(VehicleType("truck", 5, 10.0, 60.0, 15.0),),
        vehicles=(VehicleStart("truck", 0, 0),),
        t0=0.0, t1=1000.0, walk_mps=1.0, ride_mps=4.0, detour_factor=1.0, detour_limit_m=50.0,
    )
    return World(cfg, students)


def test_hand_borrow_at_origin():
    # 起點就在 A，A 有車：借車，還到離終點最近的 B，騎 100 m 花 25 s。
    w = control.run(tiny((1, 0), [StudentSpec(0.0, (0, 0), (100, 0), SEQUENTIAL)]), control.no_dispatch)
    s = w.students[0]
    assert (s.borrow_station, s.return_station) == (0, 1)
    assert (s.walked_m, s.ridden_m, s.waited_s) == (0.0, 100.0, 0.0)
    assert s.done_t == 25.0
    assert w.bikes == [0, 1]


def test_hand_no_bike_walks_all_the_way():
    # 兩站都沒車：試 A、再試 B（都順路），最後走到終點，總共走 100 m，沒有騎車。
    w = control.run(tiny((0, 0), [StudentSpec(0.0, (0, 0), (100, 0), SEQUENTIAL)]), control.no_dispatch)
    s = w.students[0]
    assert s.borrow_t is None and s.state == "done"
    assert s.walked_m == 100.0 and s.done_t == 100.0
    assert s.tried == {0, 1}


def test_hand_wait_then_served_by_return():
    # 甲在 A 等（A 沒車），乙在 t=10 從 B 騎到 A 還車（25 s 後到），甲立刻借走。
    studs = [StudentSpec(0.0, (0, 0), (100, 0), WAIT, patience_s=300.0),
             StudentSpec(10.0, (100, 0), (0, 0), SEQUENTIAL)]
    w = control.run(tiny((0, 1), studs), control.no_dispatch)
    a, b = w.students
    assert b.return_station == 0 and b.return_t == 35.0
    assert a.borrow_station == 0 and a.borrow_t == 35.0 and a.waited_s == 35.0
    assert a.return_station == 1 and a.done_t == 60.0


def test_hand_wait_timeout_then_walk():
    # 甲在 A 等 30 s 沒車，改成一站一站試：B 也沒車，走到終點。
    studs = [StudentSpec(0.0, (0, 0), (100, 0), WAIT, patience_s=30.0)]
    w = control.run(tiny((0, 0), studs), control.no_dispatch)
    s = w.students[0]
    assert s.waited_s == 30.0 and s.walked_m == 100.0 and s.done_t == 130.0


def test_hand_found_bike_but_riding_pointless():
    # B 滿了：A 借走一輛後，唯一有空位的就是 A 本身，騎車沒有意義，所以不借，直接走到終點。
    studs = [StudentSpec(0.0, (0, 0), (100, 0), APP)]
    w = control.run(tiny((1, 1), studs, caps=(1, 1)), control.no_dispatch)
    s = w.students[0]
    assert s.borrow_t is None and s.walked_m == 100.0
    assert any(e["kind"] == "skip_ride" for e in w.log)


def test_hand_full_return_goes_elsewhere():
    # 甲、乙同時在 A 借車，都選 B（B 只有 1 個空位）。t=25 甲先還，乙發現 B 滿了，
    # 看 app 改還 A，騎回 A（t=50），再走 100 m 到終點（t=150）。
    studs = [StudentSpec(0.0, (0, 0), (100, 0), SEQUENTIAL),
             StudentSpec(0.0, (0, 0), (100, 0), SEQUENTIAL)]
    w = control.run(tiny((2, 0), studs, caps=(3, 1)), control.no_dispatch)
    a, b = w.students
    assert a.return_station == 1 and a.done_t == 25.0
    assert b.return_station == 0 and b.return_t == 50.0
    assert (b.ridden_m, b.walked_m, b.done_t) == (200.0, 100.0, 150.0)
    assert [e["kind"] for e in w.log if e.get("student") == 1].count("full") == 1


def test_truck_moves_bikes_at_job_end():
    w = tiny((2, 0), [])
    assert w.advance() == [0]
    w.command(0, ("LOAD", 0, 3))           # 只有 2 輛，做完時取 min(3, 2)
    assert w.bikes == [2, 0]               # 開始時還沒搬
    assert w.advance() == [0]
    assert w.t == 60.0 + 15.0 * 3 and w.bikes == [0, 0] and w.vehicles[0].load == 2
    w.command(0, ("EDGE", 0))
    assert w.advance() == [0] and w.vehicles[0].node == 1
    w.command(0, ("UNLOAD", 1, 2))
    w.advance()
    assert w.bikes == [0, 2] and w.vehicles[0].load == 0


def test_invalid_commands_raise():
    w = tiny((1, 0), [])
    w.advance()
    for bad in (("UNLOAD", 1, 1), ("LOAD", 0, 0), ("WAIT", 0), ("FLY",)):
        try:
            w.command(0, bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad} should raise")


# ---------- 觀測層 ----------

def test_observation_layer():
    w = control.run(World(small.config(), small.demand()), control.no_dispatch)
    snaps = observe.snapshots(w, every_s=600)
    times = sorted({r[0] for r in snaps})
    assert times[0] == w.cfg.t0 and all(b - a == 600 for a, b in zip(times, times[1:]))
    assert all(r[2] + r[3] == next(st.capacity for st in w.cfg.stations if st.name == r[1]) for r in snaps)
    tix = observe.tickets(w)
    assert len(tix) == sum(s.borrow_t is not None for s in w.students)
    assert all(r[0] % 3600 == 0 and r[2] % 3600 == 0 for r in tix)


def test_full_return_rechecks_app_live():
    # 審查找到的情境：X 在 R1 遇到滿站改去 R2；途中 R1 有人借走一輛空出一格；
    # X 在 R2 又遇到滿站，即時的 app 會顯示 R1 有空位，所以騎回 R1（離終點 10 m）。
    stations = (Station("O", (0, 0), 0, 5), Station("R1", (1000, 0), 1, 1),
                Station("R2", (1000, 100), 2, 1), Station("R3", (0, 100), 3, 5))
    cfg = Config(nodes=((0, 0), (1000, 0), (1000, 100), (0, 100)),
                 edges=(Edge(0, 1, 1000.0), Edge(1, 2, 100.0), Edge(2, 3, 1000.0)),
                 stations=stations, bikes0=(3, 0, 0, 0),
                 vehicle_types=(VehicleType("truck", 5, 10.0, 60.0, 15.0),),
                 vehicles=(VehicleStart("truck", 3, 0),), t0=0.0, t1=3000.0,
                 walk_mps=1.0, ride_mps=4.0, detour_factor=1.0, detour_limit_m=50.0)
    dem = [StudentSpec(0.0, (0, 0), (1000, -10), SEQUENTIAL),
           StudentSpec(5.0, (0, 0), (1010, 0), SEQUENTIAL),
           StudentSpec(10.0, (0, 0), (1000, 110), SEQUENTIAL),
           StudentSpec(265.0, (1000, 0), (0, -10), SEQUENTIAL)]
    w = control.run(World(cfg, dem), control.no_dispatch)
    x = w.students[1]
    assert x.return_station == 1 and x.return_t == 305.0
    assert x.walked_m == 10.0 and x.ridden_m == 1200.0   # O→R1 1000、R1→R2 100、R2→R1 100


def test_snapshots_match_true_counts():
    # 不靠事件紀錄：用 run_until 停在每個快照時刻，直接讀世界的車數來比對（不調度）。
    cfg, dem = small.config(), small.demand()
    full = World(cfg, dem)
    full.run_until(10 * 3600)
    snaps = observe.snapshots(full, every_s=600)
    probe = World(cfg, dem)
    names = [st.name for st in cfg.stations]
    for t in sorted({r[0] for r in snaps}):
        probe.run_until(t)
        for r in (r for r in snaps if r[0] == t):
            assert r[2] == probe.bikes[names.index(r[1])], (t, r)


def test_run_until_keeps_vehicle_waiting():
    w = World(small.config(), small.demand())
    w.run_until(7 * 3600 + 900)
    assert w.t == 7 * 3600 + 900 and w.pending == {0} and w.vehicles[0].node == 3


def test_more_invalid_commands_and_configs():
    w = tiny((1, 0), [])
    w.advance()
    w.command(0, ("WAIT", 10.0))
    try:
        w.command(0, ("WAIT", 10.0))            # 車正在忙
        raise AssertionError("busy vehicle should reject commands")
    except ValueError:
        pass
    cfg = Config(nodes=((0, 0), (1, 0), (2, 0)), edges=(Edge(0, 1, 1.0), Edge(1, 2, 1.0, frozenset({"bike_path"}))),
                 stations=(Station("A", (0, 0), 0, 1),), bikes0=(0,),
                 vehicle_types=(VehicleType("truck", 1, 1.0, 1.0, 1.0),),
                 vehicles=(VehicleStart("truck", 0, 0),), t0=0.0, t1=100.0)
    w = World(cfg, [])
    w.advance()
    for bad in (("EDGE", 1),):                 # 路段不接目前節點
        try:
            w.command(0, bad)
            raise AssertionError("should raise")
        except ValueError:
            pass
    w.command(0, ("EDGE", 0))
    w.advance()
    try:
        w.command(0, ("EDGE", 1))              # 貨車不能走 bike_path
        raise AssertionError("should raise")
    except ValueError:
        pass
    try:
        control.next_edge(w, 0, 2, frozenset({"road"}))   # 只走 road 到不了節點 2
        raise AssertionError("should raise")
    except ValueError:
        pass
    for bikes0, studs in (((3, 0), []),                                   # 3 輛車只有 2+... 個柱位
                          ((0, 0), [StudentSpec(0.0, (0, 0), (1, 0), SEQUENTIAL, -1.0)])):
        try:
            tiny(bikes0, studs, caps=(2, 0))
            raise AssertionError("bad config should raise")
        except ValueError:
            pass


def test_no_commands_after_t1():
    w = tiny((1, 0), [])
    w.advance()
    w.command(0, ("WAIT", 2000.0))               # 跨過 t1=1000
    assert w.advance() == [] and w.t == 2000.0
    try:
        w.pending.add(0)
        w.command(0, ("WAIT", 1.0))
        raise AssertionError("commands after t1 should raise")
    except ValueError:
        pass


def test_same_second_supply_first():
    # 甲在 A 等，耐心剛好到期的那一秒，乙在 A 還車：先處理還車，甲借到車（不是先放棄）。
    studs = [StudentSpec(0.0, (0, 0), (100, 0), WAIT, patience_s=35.0),
             StudentSpec(10.0, (100, 0), (0, 0), SEQUENTIAL)]
    w = control.run(tiny((0, 1), studs), control.no_dispatch)
    a = w.students[0]
    assert a.borrow_station == 0 and a.borrow_t == 35.0 and a.waited_s == 35.0


def test_no_waiting_for_a_bike_nobody_would_ride():
    # 審查找到的情境：A 是離終點最近的站。A 沒車時，先等再走型的學生不該等，直接走到終點；
    # 結果要和 A 有車時一樣（有車時也是 skip_ride 直接走）。
    stu = [StudentSpec(0.0, (0, 0), (-60, 0), WAIT, patience_s=120.0)]
    empty = control.run(tiny((0, 0), stu), control.no_dispatch).students[0]
    one = control.run(tiny((1, 0), stu), control.no_dispatch).students[0]
    assert empty.waited_s == 0.0 and empty.walked_m == one.walked_m == 60.0
    assert empty.done_t == one.done_t == 60.0


# ---------- 範圍外進出 ----------

def test_from_outside_rides_in_then_walks():
    # 從 (-200,0) 騎進來，終點 (100,30)：離終點最近、有空位的是 B，騎 300 m 花 75 s，再走 30 m。
    stu = StudentSpec(0.0, (-200, 0), (100, 30), SEQUENTIAL, from_outside=True)
    w = control.run(tiny((0, 0), [stu]), control.no_dispatch)
    s = w.students[0]
    assert (s.borrow_station, s.borrow_t, s.return_station, s.return_t) == (OUTSIDE, 0.0, 1, 75.0)
    assert (s.ridden_m, s.walked_m, s.waited_s, s.done_t) == (300.0, 30.0, 0.0, 105.0)
    assert w.bikes == [0, 1] and (w.bikes_in, w.bikes_out) == (1, 0) and conserved(w)
    assert observe.tickets(w) == [(0, "範圍外", 0, "B", 75)]
    assert {r[1] for r in observe.snapshots(w)} == {"A", "B"}
    assert observe.totals(w)["bikes_in"] == 1


def test_every_dock_full_raises():
    # 兩站都滿。騎進來的人看 app 沒有空位：直接報錯（使用者 2026-12-11 決定）。
    stu = StudentSpec(0.0, (-200, 0), (100, 0), SEQUENTIAL, from_outside=True)
    try:
        control.run(tiny((1, 1), [stu], caps=(1, 1)), control.no_dispatch)
    except AllDocksFull:
        pass
    else:
        raise AssertionError("expected AllDocksFull")
    # 範圍內騎到滿站、其他站也都滿：同樣報錯。學生 0 在 A 借車要騎到 B（t=25 到）；
    # 途中兩位騎進來的人把 B（t=3.5）和 A（t=3.25）還滿。
    dem = [StudentSpec(0.0, (0, 0), (300, 0), SEQUENTIAL),
           StudentSpec(1.0, (90, 0), (100, 0), SEQUENTIAL, from_outside=True),
           StudentSpec(2.0, (5, 0), (0, 0), SEQUENTIAL, from_outside=True)]
    try:
        control.run(tiny((1, 1), dem, caps=(1, 2)), control.no_dispatch)
    except AllDocksFull:
        pass
    else:
        raise AssertionError("expected AllDocksFull")


def test_to_outside_rides_out_without_walking():
    # 從 (0,40) 走 40 m 到 A 借車，騎 300 m 到範圍邊界 (0,-300) 離開（t=40+75），之後不走路。
    out = StudentSpec(0.0, (0, 40), (0, -300), SEQUENTIAL, to_outside=True)
    w = control.run(tiny((1, 0), [out]), control.no_dispatch)
    s = w.students[0]
    assert (s.borrow_station, s.borrow_t, s.return_station, s.return_t) == (0, 40.0, OUTSIDE, 115.0)
    assert (s.walked_m, s.ridden_m, s.done_t, s.state) == (40.0, 300.0, 115.0, "done")
    assert w.bikes == [0, 0] and (w.bikes_in, w.bikes_out) == (0, 1) and conserved(w)
    assert observe.tickets(w) == [(0, "A", 0, "範圍外", 75)]
    # 同一位學生如果終點在範圍內：A 本身就是離終點最近的可還站，騎車沒有意義，直接走 300 m。
    inside = control.run(tiny((1, 0), [dataclasses.replace(out, to_outside=False)]), control.no_dispatch)
    assert inside.students[0].borrow_t is None and inside.students[0].walked_m == 340.0
    # 一路都借不到車：走到範圍邊界，不放棄，也沒有車騎出去。
    none = control.run(tiny((0, 0), [out]), control.no_dispatch)
    assert none.students[0].walked_m == 340.0 and none.students[0].done_t == 340.0
    assert none.bikes_out == 0


def mixed_demand(seed, n=60):
    """小環境裡隨機但固定的需求：每 6 人有 1 人騎進來、1 人騎出去。

    騎進來的最多 10 人，7 + 10 輛車不超過 20 個柱位，不會有人永遠找不到空位。
    """
    rng = random.Random(seed)
    out = []
    for k in range(n):
        out.append(StudentSpec(
            t=7 * 3600 + rng.uniform(0, 7200),
            origin=(rng.uniform(-150, 300), rng.uniform(-100, 900)),
            dest=(rng.uniform(-150, 300), rng.uniform(-100, 900)),
            kind=rng.choice((SEQUENTIAL, WAIT, APP)), patience_s=rng.choice((0.0, 60.0, 180.0)),
            from_outside=k % 6 == 0, to_outside=k % 6 == 1))
    return out


def test_conservation_with_outside_flows():
    for seed in range(3):
        dem = mixed_demand(seed)
        w = World(small.config(), dem)
        t = w.t
        while not w.done:                      # 每秒停一次檢查，需要指令的車在那一秒拿到指令
            t += 1.0
            w.run_until(t)
            assert conserved(w) and in_bounds(w), t
            for i in w.ready():
                w.command(i, control.simple_rule(w, i))
        assert all(s.state == "done" for s in w.students)
        assert w.bikes_in == sum(s.from_outside for s in dem) == 10
        exits = [s for s in w.students if s.return_station == OUTSIDE]
        assert w.bikes_out == len(exits) > 0
        assert all(s.spec.to_outside for s in exits)
        assert sum(r[1] == "範圍外" for r in observe.tickets(w)) == 10
        run_checked(World(small.config(), dem), random_policy(seed))


# ---------- 單行道、不介入調度站點 ----------

def test_one_way_edges():
    # 正方形：0→1 單行 100 m，1–3、3–2 各 100 m，2–0 150 m。從 1 回 0 只能繞 1→3→2→0。
    # 從 3 回 0，經過 1 看起來比較近（200 m），但 1→0 是逆向，所以要走 3→2→0（250 m）。
    def world(edges, start):
        cfg = Config(nodes=((0, 0), (100, 0), (0, 150), (100, 150)), edges=edges,
                     stations=(Station("A", (0, 0), 0, 2),), bikes0=(0,),
                     vehicle_types=(VehicleType("truck", 5, 10.0, 60.0, 15.0),),
                     vehicles=(VehicleStart("truck", start, 0),), t0=0.0, t1=1000.0)
        return World(cfg, [])
    sq = (Edge(0, 1, 100.0, oneway=True), Edge(1, 3, 100.0), Edge(3, 2, 100.0), Edge(2, 0, 150.0))
    w = world(sq, 1)
    assert control.next_edge(w, 1, 0) == 1 and control.next_edge(w, 3, 0) == 2
    assert control.next_edge(w, 0, 1) == 0
    w.advance()
    try:
        w.command(0, ("EDGE", 0))
        raise AssertionError("wrong direction on a one-way edge should raise")
    except ValueError:
        pass
    w.command(0, ("EDGE", 1))
    assert w.advance() == [0] and w.vehicles[0].node == 3 and w.t == 10.0
    try:
        control.next_edge(world(sq[:1], 1), 1, 0)
        raise AssertionError("no way back should raise")
    except ValueError:
        pass


def test_station_without_truck_stop():
    # X 沒有貨車停靠點、車最多。學生照常在 X 借車；貨車不能在 X 裝卸，簡單規則也不會選 X。
    cfg = Config(nodes=((0, 0), (100, 0)), edges=(Edge(0, 1, 100.0),),
                 stations=(Station("A", (0, 0), 0, 2), Station("B", (100, 0), 1, 2),
                           Station("X", (50, 50), None, 3)),
                 bikes0=(0, 0, 3), vehicle_types=(VehicleType("truck", 5, 10.0, 60.0, 15.0),),
                 vehicles=(VehicleStart("truck", 0, 0),), t0=0.0, t1=1000.0,
                 walk_mps=1.0, ride_mps=4.0, detour_factor=1.0, detour_limit_m=50.0)
    stu = [StudentSpec(0.0, (50, 50), (100, 10), SEQUENTIAL)]
    w = World(cfg, stu)
    w.advance()
    for bad in (("LOAD", 2, 1), ("UNLOAD", 2, 1)):
        try:
            w.command(0, bad)
            raise AssertionError(f"{bad} should raise")
        except ValueError:
            pass
    # 範圍外也不是貨車能裝卸的站，即使貨車正停在最後一站（OUTSIDE 是 -1）
    t = tiny((0, 1), [])
    t.advance()
    t.command(0, ("EDGE", 0))
    t.advance()
    try:
        t.command(0, ("LOAD", OUTSIDE, 1))
        raise AssertionError("LOAD at OUTSIDE should raise")
    except ValueError:
        pass
    w = control.run(World(cfg, stu), control.simple_rule)
    s = w.students[0]
    assert (s.borrow_station, s.return_station) == (2, 1)
    jobs = [e["cmd"] for e in w.log if e["kind"] == "command" and e["cmd"][0] in ("LOAD", "UNLOAD")]
    assert jobs and all(c[1] != 2 for c in jobs)


# ---------- 需求清單 ----------

def test_demand_csv_round_trip():
    specs = [StudentSpec(115230.5, (120.25, -40.0), (-310.0, 655.125), APP),
             StudentSpec(28800.0, (0.0, 0.0), (10.0, 20.0), WAIT, 180.0, from_outside=True),
             StudentSpec(30000.0, (5.0, 5.0), (900.0, -1200.0), SEQUENTIAL, to_outside=True)]
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "demand.csv")
        demand.save_csv(specs, path)
        back = demand.load_csv(path)
        with open(path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    assert [s.t for s in back] == [28800.0, 30000.0, 115230.5]          # 依出現時刻排序
    for a, b in zip(sorted(specs, key=lambda s: s.t), back):
        assert (a.t, a.kind, a.patience_s, a.from_outside, a.to_outside) == \
               (b.t, b.kind, b.patience_s, b.from_outside, b.to_outside)
        for p, q in ((a.origin, b.origin), (a.dest, b.dest)):
            assert abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6
    # 模擬器座標原點就是 geo 的 LAT0、LON0，寫出來的欄位是緯度、經度
    r = next(r for r in rows if float(r["t_s"]) == 28800.0)
    assert (float(r["origin_lat"]), float(r["origin_lon"])) == (geo.LAT0, geo.LON0)
    assert (r["from_outside"], r["to_outside"]) == ("1", "0")


def test_demand_csv_reports_bad_line():
    header = ",".join(demand.COLUMNS)
    good = "28800,25.0175,121.5375,25.0180,121.5380,app,0,0,0"
    bad_rows = {"kind": "28800,25.0175,121.5375,25.0180,121.5380,bus,0,0,0",
                "t_s": "8am,25.0175,121.5375,25.0180,121.5380,app,0,0,0",
                "origin_lat": "28800,121.5375,25.0175,25.0180,121.5380,app,0,0,0",
                "patience_s": "28800,25.0175,121.5375,25.0180,121.5380,wait,-5,0,0",
                "to_outside": "28800,25.0175,121.5375,25.0180,121.5380,app,0,1,1",
                "fields": "28800,25.0175,121.5375,25.0180,app,0,0,0"}
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "demand.csv")
        for field, row in bad_rows.items():
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"{header}\n{good}\n{row}\n")
            try:
                demand.load_csv(path)
                raise AssertionError(f"{field} should raise")
            except ValueError as ex:
                assert "line 3" in str(ex) and field in str(ex), str(ex)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"t,origin_lat\n{good}\n")
        try:
            demand.load_csv(path)
            raise AssertionError("bad header should raise")
        except ValueError as ex:
            assert "line 1" in str(ex)


# ---------- 多天 ----------

def test_multi_day_runs_without_wrapping():
    # 三天、沒有需求：貨車每次等 1 小時，72 次後到 t1；快照一路記到第 3 天，時間不歸零。
    days3 = dataclasses.replace(tiny((1, 0), []).cfg, t0=0.0, t1=3 * 86400.0)
    w = control.run(World(days3, demand.empty()), lambda w, i: ("WAIT", 3600.0))
    cmds = [e["t"] for e in w.log if e["kind"] == "command"]
    assert w.done and w.t == 3 * 86400.0 and len(cmds) == 72 and cmds[-1] == 3 * 86400.0 - 3600.0
    times = sorted({r[0] for r in observe.snapshots(w)})
    assert times == [600.0 * k for k in range(len(times))] and times[-1] > 2 * 86400
    assert run_checked(World(days3, demand.empty()), control.simple_rule).t >= 3 * 86400.0
    # 第 2 天的學生和第 0 天的同一位學生走完全一樣的流程，只是時間晚兩天
    late = [StudentSpec(2 * 86400.0, (0, 0), (100, 0), SEQUENTIAL)]
    s = control.run(World(days3, late), control.no_dispatch).students[0]
    assert (s.borrow_station, s.return_station, s.done_t) == (0, 1, 2 * 86400.0 + 25.0)


if __name__ == "__main__":
    import sys
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except Exception as ex:  # noqa: BLE001
                fails += 1
                print("FAIL", name, repr(ex))
    sys.exit(1 if fails else 0)
