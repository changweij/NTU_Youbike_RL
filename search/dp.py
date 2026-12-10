"""固定需求下的精確最佳解：按時間順序的動態規劃，加上狀態合併與分支定界。

做法見 docs/最佳解搜尋設計.md。只支援 1 台貨車。
"""
from __future__ import annotations

import copy
import heapq
import itertools

from sim.world import Config, World

from . import macro as M


def _clone(world):
    world.log.clear()          # 搜尋用不到事件紀錄，清掉讓複製變快
    return copy.deepcopy(world)


def ideal_costs(cfg: Config, demand):
    """每位學生「到處都有車、到處都有位」時的成本。任何調度下，每位學生的成本都不會低於這個值。"""
    big = tuple(10 ** 6 for _ in cfg.stations)
    stations = tuple(type(s)(s.name, s.xy, s.node, 10 ** 7) for s in cfg.stations)
    w = World(type(cfg)(**{**cfg.__dict__, "stations": stations, "bikes0": big}), demand)
    M.finish(w)
    v = cfg.walk_mps
    return [s.walked_m + s.waited_s * v for s in w.students]


def bound(world, ideal):
    """下界：已經確定的成本和理想成本取大，再加總。"""
    v = world.cfg.walk_mps
    return sum(max(ideal[k], s.walked_m + s.waited_s * v) for k, s in enumerate(world.students))


def wait_only_plan(cfg: Config, demand):
    """貨車整段時間都只等待的動作序列。用來當搜尋一開始的已知答案。"""
    w = World(cfg, demand)
    plan = ()
    if w.advance():
        plan = (("WAIT", M.WAIT_S),)
        while M.apply(w, plan[-1]):
            plan += (("WAIT", M.WAIT_S),)
    return plan


def solve(cfg: Config, demand, incumbent_plan=None, max_states=2_000_000):
    """回傳 (最佳成本, 高階動作序列, 統計)。

    incumbent_plan 是一個已知的高階動作序列，它的成本用重跑得到，拿來剪枝。
    沒給時用「整段只等待」。這樣回傳的序列一定是真的做得到的。
    """
    ideal = ideal_costs(cfg, demand)
    if incumbent_plan is None:
        incumbent_plan = wait_only_plan(cfg, demand)
    root = World(cfg, demand)
    root.advance()
    best = {"cost": M.cost(replay(cfg, demand, incumbent_plan)), "plan": tuple(incumbent_plan)}
    seen = {}
    tie = itertools.count()
    heap = [(root.t, next(tie), root, ())]
    stats = {"expanded": 0, "merged": 0, "pruned": 0, "terminal": 0}
    stats_lb = sum(ideal)
    while heap:
        _, _, w, plan = heapq.heappop(heap)
        if seen.get(M.state_key(w), float("inf")) < M.cost(w):
            stats["merged"] += 1          # 放進堆積後，又有更便宜的路線走到同一個狀態
            continue
        stats["expanded"] += 1
        if stats["expanded"] > max_states:
            raise RuntimeError(f"state limit reached: {stats}")
        if best["cost"] <= stats_lb + 1e-6:
            stats["stopped_at_lower_bound"] = True
            break
        for mac in M.options(w):
            c = _clone(w)
            alive = M.apply(c, mac)
            p = plan + (mac,)
            if not alive:
                M.finish(c)
                stats["terminal"] += 1
                total = M.cost(c)
                if total < best["cost"]:
                    best = {"cost": total, "plan": p}
                continue
            if bound(c, ideal) >= best["cost"]:
                stats["pruned"] += 1
                continue
            key = M.state_key(c)
            cc = M.cost(c)
            if key in seen and seen[key] <= cc:
                stats["merged"] += 1
                continue
            seen[key] = cc
            heapq.heappush(heap, (c.t, next(tie), c, p))
    stats["lower_bound"] = sum(ideal)
    return best["cost"], best["plan"], stats


def replay(cfg: Config, demand, plan):
    """在全新的世界上照著 plan 跑一次，回傳跑完的世界。用來確認搜尋回報的成本是真的。"""
    w = World(cfg, demand)
    if not w.advance():
        return M.finish(w)
    for k, mac in enumerate(plan):
        alive = M.apply(w, mac)
        if not alive:
            assert k == len(plan) - 1, "plan 比世界還長"
            break
    return M.finish(w)


def brute_force(cfg: Config, demand):
    """不合併、不剪枝，列舉所有高階動作序列。只能用在很小的例子上，拿來對答案。"""
    best = [float("inf")]

    def dfs(w):
        for mac in M.options(w):
            c = _clone(w)
            if M.apply(c, mac):
                dfs(c)
            else:
                M.finish(c)
                best[0] = min(best[0], M.cost(c))
    root = World(cfg, demand)
    root.advance()
    dfs(root)
    return best[0]
