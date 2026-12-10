"""最佳解搜尋的檢查。用 pytest 跑，或：python3 -m search.tests.test_search"""
from __future__ import annotations

import random

from sim import control, small
from sim.world import (SEQUENTIAL, Config, Edge, Station, StudentSpec, VehicleStart,
                       VehicleType, World)
from search import dp
from search import macro as M


def tiny():
    """A (0,0) 沒車、B (200,0) 有 3 輛。3 位學生在 A 附近要往東走。貨車在 B，可以把車送到 A。"""
    cfg = Config(
        nodes=((0, 0), (200, 0)), edges=(Edge(0, 1, 200.0),),
        stations=(Station("A", (0, 0), 0, 3), Station("B", (200, 0), 1, 3)),
        bikes0=(0, 3),
        vehicle_types=(VehicleType("truck", 3, 10.0, 10.0, 5.0),),
        vehicles=(VehicleStart("truck", 1, 0),),
        t0=0.0, t1=150.0, walk_mps=1.0, ride_mps=4.0, detour_factor=1.0, detour_limit_m=50.0,
    )
    dem = [StudentSpec(t, (0, 0), (600, 0), SEQUENTIAL) for t in (60.0, 90.0, 120.0)]
    return cfg, dem


def test_dp_matches_brute_force():
    cfg, dem = tiny()
    exact = dp.brute_force(cfg, dem)
    found, plan, _ = dp.solve(cfg, dem)
    assert abs(found - exact) < 1e-9, (found, exact)


def test_replay_reproduces_cost():
    cfg, dem = tiny()
    found, plan, _ = dp.solve(cfg, dem)
    assert abs(M.cost(dp.replay(cfg, dem, plan)) - found) < 1e-9


def test_dispatch_helps_in_tiny():
    cfg, dem = tiny()
    found, _, _ = dp.solve(cfg, dem)
    none = M.cost(control.run(World(cfg, dem), control.no_dispatch))
    assert found < none


def random_macro_world(cfg, dem, seed):
    rng = random.Random(seed)
    w = World(cfg, dem)
    w.advance()
    while M.apply(w, rng.choice(M.options(w))):
        pass
    return M.finish(w)


def test_lower_bound_holds_per_student():
    cfg, dem = small.config(), small.demand()
    ideal = dp.ideal_costs(cfg, dem)
    worlds = [control.run(World(cfg, dem), p) for p in (control.no_dispatch, control.simple_rule)]
    worlds += [random_macro_world(cfg, dem, s) for s in range(5)]
    v = cfg.walk_mps
    for w in worlds:
        for k, s in enumerate(w.students):
            assert s.walked_m + s.waited_s * v >= ideal[k] - 1e-9


def test_dp_matches_brute_force_random_cases():
    # 隨機小例子：DP（含合併、剪枝、提早停止）和暴力列舉要一致，而且回傳的序列重跑後成本相同。
    rng = random.Random(0)
    for _ in range(12):
        cfg, _ = tiny()
        b = rng.randint(0, 3)
        cfg = Config(**{**cfg.__dict__, "bikes0": (b, rng.randint(0, 3)), "t1": float(rng.choice((90, 120, 150)))})
        dem = [StudentSpec(float(rng.randint(0, int(cfg.t1))), (rng.choice((0, 200)), 0),
                           (rng.choice((600, -400)), 0), rng.choice(("sequential", "wait", "app")),
                           float(rng.choice((0, 30, 90)))) for _ in range(rng.randint(1, 3))]
        exact = dp.brute_force(cfg, dem)
        found, plan, _ = dp.solve(cfg, dem)
        assert abs(found - exact) < 1e-9, (found, exact)
        assert plan is not None and abs(M.cost(dp.replay(cfg, dem, plan)) - found) < 1e-9


def test_early_stop_at_lower_bound():
    # 07:00–07:30 只有 2 位學生，整段只等待就等於下界，搜尋應該立刻停並回傳這個序列。
    cfg = small.config(t1=7.5 * 3600)
    dem = [s for s in small.demand() if s.t <= cfg.t1]
    found, plan, st = dp.solve(cfg, dem)
    assert abs(found - st["lower_bound"]) < 1e-9 and st.get("stopped_at_lower_bound")
    assert st["expanded"] <= 1 and plan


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
