"""環境外面的控制者範例：不調度、簡單規則。

「開往某站」這種高階動作屬於控制者，不屬於世界，所以最短路徑也放在這裡。
"""
from __future__ import annotations

import heapq

from .world import World


def next_edge(world: World, frm: int, to: int, tags=frozenset({"road"})):
    """從節點 frm 往節點 to、只走 tags 允許的路段、遵守單行道的最短路徑上，第一條要走的路段。

    frm == to 時回傳 None；到不了時丟 ValueError。
    """
    if frm == to:
        return None
    usable = [bool(ed.tags & tags) for ed in world.cfg.edges]
    # 從 to 往回做 Dijkstra，所以沿路段的反方向走：into[n] 是能開進 n 的 (上一個節點, 長度)
    into = [[] for _ in world.cfg.nodes]
    for e, ed in enumerate(world.cfg.edges):
        if usable[e]:
            into[ed.v].append((ed.u, ed.length_m))
            if not ed.oneway:
                into[ed.u].append((ed.v, ed.length_m))
    best = {to: 0.0}
    q = [(0.0, to)]
    while q:
        d, n = heapq.heappop(q)
        if d > best.get(n, float("inf")):
            continue
        for m, length in into[n]:
            nd = d + length
            if nd < best.get(m, float("inf")):
                best[m] = nd
                heapq.heappush(q, (nd, m))
    cands = []
    for e in world.adj[frm]:
        if not usable[e]:
            continue
        ed = world.cfg.edges[e]
        m = ed.v if ed.u == frm else ed.u
        if m in best:
            cands.append((ed.length_m + best[m], e))
    if not cands:
        raise ValueError(f"node {to} is unreachable from node {frm}")
    return min(cands)[1]


def no_dispatch(world: World, i: int):
    return ("WAIT", world.cfg.t1 - world.t)


def simple_rule(world: World, i: int):
    """空車就去車最多的站裝滿，有車就去車最少的站卸光。只考慮貨車能停的站。"""
    veh = world.vehicles[i]
    st = world.cfg.stations
    stops = [s for s in range(len(st)) if st[s].node is not None]
    if veh.load == 0:
        target = max(stops, key=lambda s: (world.bikes[s], -s))
        kind, k = "LOAD", min(veh.vtype.capacity, world.bikes[target])
    else:
        target = min(stops, key=lambda s: (world.bikes[s] / st[s].capacity, s))
        kind, k = "UNLOAD", min(veh.load, st[target].capacity - world.bikes[target])
    e = next_edge(world, veh.node, st[target].node, veh.vtype.tags)
    if e is not None:
        return ("EDGE", e)
    if k >= 1:
        return (kind, target, k)
    return ("WAIT", 60.0)


def run(world: World, policy):
    while True:
        ready = world.advance()
        if not ready:
            return world
        for i in ready:
            world.command(i, policy(world, i))
