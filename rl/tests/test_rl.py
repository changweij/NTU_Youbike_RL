"""訓練前的 5 項檢查。用 pytest 跑，或：python3 -m rl.tests.test_rl"""
from __future__ import annotations

import copy
import random

import numpy as np

from rl import nn
from rl.episode import Episode
from rl.ppo import PPOConfig, greedy_cost, train
from sim.world import (SEQUENTIAL, WAIT, Config, Edge, Station, StudentSpec, VehicleStart,
                       VehicleType)


def tiny_config():
    """3 站排成一直線：宿舍 D1 (0,0)、D2 (150,0)，教學區 C (800,0)。貨車停在 C，車上沒車。
    所有選站序列共 1,517 種，只有 1 種達到最低成本，所以能真正檢驗 PPO 有沒有學到。
    """
    return Config(
        nodes=((0, 0), (150, 0), (800, 0)), edges=(Edge(0, 1, 150.0), Edge(1, 2, 650.0)),
        stations=(Station("D1", (0, 0), 0, 3), Station("D2", (150, 0), 1, 3), Station("C", (800, 0), 2, 6)),
        bikes0=(1, 1, 4),
        vehicle_types=(VehicleType("truck", 3, 8.0, 20.0, 5.0),),
        vehicles=(VehicleStart("truck", 2, 0),),
        t0=0.0, t1=420.0, walk_mps=1.2, ride_mps=4.0, detour_factor=1.0, detour_limit_m=60.0,
    )


def tiny_demand():
    kinds = (SEQUENTIAL, WAIT)
    times = (150, 180, 210, 240, 270, 300, 330, 360)
    return [StudentSpec(float(t), (75 * (n % 3), -10), (850, 0), kinds[n % 2], 60.0)
            for n, t in enumerate(times)]


def tiny_episode():
    return Episode(tiny_config, tiny_demand)


def exhaustive_best(episode):
    """列舉所有選站序列，回傳最低總成本。"""
    best = [float("inf")]

    def dfs(ep):
        for a in range(ep.n_actions):
            e2 = copy.deepcopy(ep)
            _, _, done, _ = e2.step(a)
            if done:
                best[0] = min(best[0], e2.cost)
            else:
                dfs(e2)
    episode.reset()
    dfs(episode)
    return best[0]


def test_reward_sum_equals_minus_cost():
    ep = Episode()
    for seed in range(5):
        rng = random.Random(seed)
        ep.reset()
        total, done = 0.0, False
        while not done:
            _, r, done, _ = ep.step(rng.randrange(ep.n_actions))
            total += r
        assert abs(total / ep.reward_scale + ep.cost) < 1e-6


def test_obs_in_unit_range():
    ep = Episode()
    rng = random.Random(0)
    for _ in range(3):
        o, done = ep.reset(), False
        while not done:
            assert o.shape == (ep.obs_dim,) and o.min() >= 0.0 and o.max() <= 1.0
            o, _, done, _ = ep.step(rng.randrange(ep.n_actions))


def test_gradients_match_finite_differences():
    rng = np.random.default_rng(0)
    p = nn.init_params(8, 3, hidden=16, seed=1)
    for k in p:
        p[k] = p[k] + 0.1 * rng.standard_normal(p[k].shape)
    x = rng.random((32, 8))
    a = rng.integers(0, 3, 32)
    old_logp = nn.log_softmax(nn.forward(p, x)[0])[np.arange(32), a] + 0.05 * rng.standard_normal(32)
    adv = rng.standard_normal(32)
    ret = rng.standard_normal(32)
    _, _, g = nn.ppo_loss_and_grads(p, x, a, old_logp, adv, ret)
    eps = 1e-6
    worst = 0.0
    for k in p:
        flat = p[k].reshape(-1)
        for j in rng.choice(flat.size, size=min(6, flat.size), replace=False):
            orig = flat[j]
            flat[j] = orig + eps
            lp = nn.ppo_loss_and_grads(p, x, a, old_logp, adv, ret)[0]
            flat[j] = orig - eps
            lm = nn.ppo_loss_and_grads(p, x, a, old_logp, adv, ret)[0]
            flat[j] = orig
            num = (lp - lm) / (2 * eps)
            ana = g[k].reshape(-1)[j]
            worst = max(worst, abs(num - ana) / max(1e-8, abs(num) + abs(ana)))
    assert worst < 1e-5, worst


def test_training_is_reproducible():
    cfg = PPOConfig(total_steps=512, n_steps=256, minibatch=64, epochs=2, seed=3)
    p1, h1 = train(cfg, tiny_episode())
    p2, h2 = train(cfg, tiny_episode())
    assert all(np.array_equal(p1[k], p2[k]) for k in p1)
    assert h1 == h2


def test_ppo_finds_exhaustive_optimum_on_tiny():
    best = exhaustive_best(tiny_episode())
    # 2026-12-03 量測：預設設定（entropy 0.01、學習率遞減、4 萬步）三個種子都停在第二好的 2,127；
    # 改成 entropy 0.03、不遞減、16 萬步後，6 個種子中 5 個找到最佳的 2,049。
    cfg = PPOConfig(total_steps=163_840, n_steps=2048, minibatch=256, epochs=10, seed=0,
                    ent_coef=0.03, anneal_lr=False)
    params, hist = train(cfg, tiny_episode())
    cost, _ = greedy_cost(params, tiny_episode())
    assert abs(cost - best) < 1e-6, (cost, best, [h["greedy_cost"] for h in hist])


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
                print("FAIL", name, repr(ex)[:500])
    sys.exit(1 if fails else 0)
