"""PPO 和世界模擬器之間的回合執行器。SAR 只定義在這裡，sim/ 完全不知道 RL。

- 動作 a：選第 a 個站。站點任務的規則見 station_task。
- 觀測：8 個數字（3 站時），全部在 0 到 1 之間，見 Episode.obs。
- reward：兩次決策之間增加的成本，取負號，再乘 reward_scale（預設 1/1000）。
"""
from __future__ import annotations

import numpy as np

from search import macro as M
from sim import small
from sim.world import World


def station_task(world: World, s: int, i: int = 0) -> bool:
    """選站 s：不在 s 就先開過去。到了依序判斷：
    車上有車且站有空位就卸光；車上沒車且站有車就裝滿；都做不到就原地等 60 秒。
    回傳 False 表示調度時間已結束。
    """
    veh = world.vehicles[i]
    st = world.cfg.stations[s]
    if st.node != veh.node and not M.apply(world, ("GO", s), i):
        return False
    if veh.load > 0 and world.bikes[s] < st.capacity:
        mac = ("UNLOAD_ALL", s)
    elif veh.load == 0 and world.bikes[s] > 0:
        mac = ("LOAD_ALL", s)
    else:
        mac = ("WAIT", 60.0)
    return M.apply(world, mac, i)


class Episode:
    def __init__(self, config=small.config, demand=small.demand, reward_scale=1e-3):
        self.config_fn = config
        self.demand_fn = demand
        self.reward_scale = reward_scale
        self.world = None

    @property
    def n_actions(self):
        return len(self.config_fn().stations)

    @property
    def obs_dim(self):
        return 2 * self.n_actions + 2

    def reset(self):
        self.world = World(self.config_fn(), self.demand_fn())
        self.alive = bool(self.world.advance())
        if not self.alive:
            M.finish(self.world)
        self.cost = M.cost(self.world)
        return self.obs()

    def obs(self):
        w = self.world
        st = w.cfg.stations
        veh = w.vehicles[0]
        fill = [w.bikes[s] / st[s].capacity for s in range(len(st))]
        here = [1.0 if st[s].node == veh.node and veh.edge is None else 0.0 for s in range(len(st))]
        load = veh.load / veh.vtype.capacity
        frac = min(max((w.t - w.cfg.t0) / (w.cfg.t1 - w.cfg.t0), 0.0), 1.0)
        return np.array(fill + here + [load, frac], dtype=np.float64)

    def step(self, a: int):
        if not self.alive:
            raise RuntimeError("episode is over; call reset()")
        t_before = self.world.t
        self.alive = station_task(self.world, int(a))
        if not self.alive:
            M.finish(self.world)
        c = M.cost(self.world)
        r = -(c - self.cost) * self.reward_scale
        self.cost = c
        info = {"elapsed_s": self.world.t - t_before, "cost": c}
        return self.obs(), r, not self.alive, info
