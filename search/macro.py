"""環境外面的高階動作（macro），只在貨車停在站點時做決定。

世界本身只懂路網上的物理動作。這裡把它們包成四種高階動作：
- ("GO", s)：沿最短路徑開到站 s，路上經過的路口自動往下開。
- ("LOAD_ALL", s)：在目前所在的站 s 裝到滿，或裝光這站的車。
- ("UNLOAD_ALL", s)：在目前所在的站 s 卸光，或卸到這站滿。
- ("WAIT", 秒數)
"""
from __future__ import annotations

from sim.control import next_edge
from sim.world import World

WAIT_S = 60.0


def cost(world: World):
    """暫定成本（使用者 2026-12-03 確認）：學生總走路公尺 + 總等待秒數 × 走路速度。"""
    v = world.cfg.walk_mps
    return sum(s.walked_m + s.waited_s * v for s in world.students)


def options(world: World, i=0):
    """貨車 i 停在站點時，所有可行的高階動作。"""
    veh = world.vehicles[i]
    opts = []
    for s in world.stations_at(veh.node):
        if veh.load < veh.vtype.capacity and world.bikes[s] > 0:
            opts.append(("LOAD_ALL", s))
        if veh.load > 0 and world.bikes[s] < world.cfg.stations[s].capacity:
            opts.append(("UNLOAD_ALL", s))
    seen = {veh.node}
    for t, st in enumerate(world.cfg.stations):
        if st.node is not None and st.node not in seen:
            seen.add(st.node)
            opts.append(("GO", t))
    opts.append(("WAIT", WAIT_S))
    return opts


def apply(world: World, macro, i=0):
    """在 world 上執行一個高階動作，一直推進到貨車下一次停在站點、需要決定為止。

    回傳 True 表示還要再決定；False 表示調度時間結束，世界已跑完。
    """
    veh = world.vehicles[i]
    kind = macro[0]
    if kind == "GO":
        target = world.cfg.stations[macro[1]].node
        while True:
            e = next_edge(world, veh.node, target, veh.vtype.tags)
            if e is None:
                break
            world.command(i, ("EDGE", e))
            if not world.advance():
                return False
    else:
        if kind == "LOAD_ALL":
            s = macro[1]
            world.command(i, ("LOAD", s, min(veh.vtype.capacity - veh.load, world.bikes[s])))
        elif kind == "UNLOAD_ALL":
            s = macro[1]
            cap = world.cfg.stations[s].capacity
            world.command(i, ("UNLOAD", s, min(veh.load, cap - world.bikes[s])))
        elif kind == "WAIT":
            world.command(i, ("WAIT", macro[1]))
        else:
            raise ValueError(f"unknown macro {macro!r}")
        if not world.advance():
            return False
    return True


def finish(world: World):
    """調度時間結束後，把還在路上的學生跑完。"""
    while world.advance():
        for j in world.ready():
            world.command(j, ("WAIT", world.cfg.t1 - world.t))
    return world


def state_key(world: World):
    """世界未來怎麼演化只取決於這個 key。累計的成本（走了幾公尺、等了幾秒）不在裡面。"""
    stu = tuple((s.state, s.pos, s.behavior, frozenset(s.tried),
                 s.waited_once, s.wait_since, s.wait_station, s.token, s.borrow_station is None)
                for s in world.students)
    veh = tuple((v.node, v.load, v.edge, v.job, v.busy_until) for v in world.vehicles)
    q = tuple(sorted((e[0], e[1], e[2], e[4], e[5]) for e in world._q))
    return (world.t, tuple(world.bikes), tuple(map(tuple, world.waiting)), veh,
            tuple(sorted(world.pending)), stu, q)
