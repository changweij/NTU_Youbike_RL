"""v3 的檢查。用法（在 final project/ 底下）：python3 -m rl.v5.tests.test_v3"""
import ctypes
import tempfile

import numpy as np

from rl.v5 import fastnet as Q
from rl.v5 import net as N
from rl.v5.env import NA
from rl.v5.ppo import *
from sim import control, ntu
from sim.world import APP, OUTSIDE, StudentSpec, World

DAYS, START = 3, "2025-04-14"


def specs(e):
    f = lambda s: OUTSIDE if s >= 79 else int(s)
    return [StudentSpec(float(q["t"]), f(q["o"]), f(q["d"]), APP) for q in e.students]


def random_run(e, use_rates=True, seed=0, until=None):
    env, rng = VecEnv(1, use_rates), np.random.default_rng(seed)
    x, g, m = env.reset([e])
    trace, seen, total = [], [], 0.
    while env.live and (until is None or env.times()[0] <= until):
        a = int(rng.choice(np.flatnonzero(m[0])))
        trace.append((env.L.env_cur(ctypes.c_void_p(env.ptr[0])), env.times()[0], a))
        seen.append((x[0], g[0], m[0]))
        total += env.step([a])[1][0]
        x, g, m = env.obs()
    return env, trace, seen, total


def test_official_world_agrees_over_days():
    """連續 3 天：同一串動作在官方 sim.world.World 重做，決策時刻、成本、搬車、公里、最後車數都相同。動作的意思在這裡用 Python 另寫一次。"""
    e = D.episode(START, 5, DAYS)
    env, trace, _, total = random_run(e)
    at_cut = env.info(0)
    assert abs(total + (at_cut["cost"] - at_cut["ideal"]) * 1e-3) < 1e-6
    env.finish(0)
    info = env.info(0)
    cfg = ntu.config(t0=0.0, t1=DAYS * 86400.0, bikes0=tuple(int(b) for b in e.bikes0))
    w, st = World(cfg, specs(e)), cfg.stations
    stops = [s for s in range(79) if st[s].node is not None]
    far = {s: W.drive_to(cfg, st[s].node) for s in stops}
    goal, todo, left = {}, {}, list(trace)
    while True:
        ready = w.advance()
        if not ready:
            break
        for i in ready:
            v = w.vehicles[i]
            while True:
                if i in goal:
                    s = goal[i]
                    if v.node != st[s].node:
                        ends = [(q, cfg.edges[q].v if cfg.edges[q].u == v.node else cfg.edges[q].u) for q in w.adj[v.node]]
                        w.command(i, ("EDGE", min((cfg.edges[q].length_m + far[s][n], q) for q, n in ends)[1]))
                        break
                    del goal[i]
                    k = todo.pop(i)
                    q = min(k, v.load, st[s].capacity - w.bikes[s]) if k > 0 else min(-k, 14 - v.load, w.bikes[s])
                    if q > 0:
                        w.command(i, ("UNLOAD" if k > 0 else "LOAD", s, q))
                        break
                # 兩台車在同一瞬間閒下來時，浮點誤差可能讓先後對調，所以在同一瞬間的紀錄裡找這台車
                k = next(k for k, q in enumerate(left) if q[0] == i)
                _, t, a = left.pop(k)
                assert abs(t - w.t) < 1e-5 and all(abs(q[1] - w.t) < 1e-5 for q in left[:k]), (i, t, w.t)
                if a == NA - 1:
                    w.command(i, ("WAIT", 60.0))
                    break
                goal[i], todo[i] = stops[a // 6], (-4, -9, -14, 4, 9, 14)[a % 6]
    assert not left
    cost = sum(s.done_t - s.spec.t for s in w.students)
    assert abs(cost - info["cost"]) < 1e-2 and list(w.bikes) == list(info["bikes"]), (cost, info["cost"])
    assert sum(v.moved for v in w.vehicles) == info["moved"]
    w0 = control.run(World(cfg, specs(e)), control.no_dispatch)
    assert abs(sum(s.done_t - s.spec.t for s in w0.students) - base_costs([e])[0]) < 1e-2


def test_week_is_five_consecutive_weekdays():
    """固定名單的每一天，借車數等於需求檔那一天的借車數。重抽的兩次不同，總量相差不到 5%。"""
    import datetime as dt
    for w in D.TRAIN + D.VAL + D.TEST:
        assert dt.date.fromisoformat(w).weekday() == 0
        e, i = D.episode(w, None), D.G.index(w)
        got = np.bincount((e.students["t"] // 86400).astype(int), minlength=5)
        assert list(got) == [len(D.G.rows(i + q, None)[0]) for q in range(5)] and (np.diff(e.students["t"]) >= 0).all()
        assert [D.G.table()["dates"][i + q] for q in range(5)] == [str(dt.date.fromisoformat(w) + dt.timedelta(q)) for q in range(5)]
    x, y = D.episode(START, 1).students, D.episode(START, 2).students
    assert len(x) != len(y) and abs(len(x) / len(e.students) - 1) < .5 and abs(len(x) / len(y) - 1) < .05


def test_friday_night_leads_to_monday():
    """週五 24:00 切斷時的觀測，星期要是週一，時刻要是 00:00。"""
    s, env = new_state(Config(hidden=16)), VecEnv(1)
    _, last, _ = rollout(env, [D.episode(START, 0)], s["actor"], np.random.default_rng(0), keep=True)
    assert np.allclose(last[0][1][:2], [0, 1], atol=1e-6) and list(last[0][1][14:19]) == [1, 0, 0, 0, 0]


def test_bikes_carry_over_midnight():
    """跑 2 天，和「跑到第 1 天結束」比：午夜的車數相同，而且沒有被快照重設。"""
    one, two = D.episode(START, 9, 1), D.episode(START, 9, 2)
    first = two._replace(t1=86400.0)
    env, _, _, _ = random_run(first)
    mid = env.info(0)["bikes"]
    env2, tr, seen, _ = random_run(two)
    k = next(j for j, q in enumerate(tr) if q[1] >= 86400.0)
    caps = np.array([W.cworld().cap[W.cworld().stops[q]] for q in range(NSTOP)])
    near = np.round(seen[k][0][:, 0] * caps)
    here = np.array([mid[W.cworld().stops[q]] for q in range(NSTOP)])
    assert np.abs(near - here).sum() < 40 and np.abs(D.G.table()["bikes0"][D.G.index(START) + 1] - mid).sum() > 100


def test_observation_does_not_see_the_future():
    """第 2 天中午之後的學生換掉，之前的觀測、遮罩要完全相同。"""
    e, f, cut = D.episode(START, 1, 2), D.episode("2025-03-10", 2, 2), 1.5 * 86400
    mixed = e._replace(students=np.concatenate([e.students[e.students["t"] <= cut], f.students[f.students["t"] > cut]]))
    a, b = random_run(e, True, until=cut)[2], random_run(mixed, True, until=cut)[2]
    assert len(a) == len(b) > 1000 and all(np.array_equal(p, q) for u, v in zip(a, b) for p, q in zip(u, v))


def test_masked_actions_never_chosen_and_do_something():
    s, env = new_state(Config(hidden=16)), VecEnv(1)
    data, last, _ = rollout(env, [D.episode(START, 0, 1)], s["actor"], np.random.default_rng(0), keep=True)
    assert all(q[2][q[3]] for q in data[0]) and last[0][0].shape == (NSTOP, env.F)
    for q in data[0]:
        x, m = q[0], q[2][:-1].reshape(NSTOP, 6)
        load = round(float(x[0, 15]) * 14)
        assert not (load == 0 and m[:, 3:].any()) and not (load == 14 and m[:, :3].any())
        assert not m[x[:, 13] == 1, :3].any() and not m[x[:, 14] == 1, 3:].any()


def test_gradients():
    """float64 數值微分。"""
    r = np.random.default_rng(0)
    B, S, F, Gd = 6, 5, 7, 4
    cast = lambda p: {k: v.astype(np.float64) for k, v in p.items()}
    pa, pc = cast(N.init(F, Gd, S, 8, 6, 1, 1.)), cast(N.init(F, Gd, S, 8, 1, 2, 1.))
    x, g, m = r.normal(size=(B, S, F)), r.normal(size=(B, Gd)), r.random((B, S * 6 + 1)) < .6
    m[:, -1] = True
    a = np.array([r.choice(np.flatnonzero(q)) for q in m])
    old, adv, tgt = N.log_probs(pa, x, g, m)[0][np.arange(B), a] + r.normal(size=B) * .2, r.normal(size=B), r.normal(size=B)
    f32, N.f32 = N.f32, np.float64
    try:
        for p, f in ((pa, lambda q: N.actor_grads(q, x, g, m, a, old, adv, .2, .01)), (pc, lambda q: N.critic_grads(q, x, g, tgt))):
            grad = f(p)[1]
            for k in p:
                for _ in range(4):
                    i = tuple(r.integers(n) for n in p[k].shape)
                    keep, h = p[k][i], 1e-6
                    p[k][i] = keep + h; up = f(p)[0]["loss"]
                    p[k][i] = keep - h; dn = f(p)[0]["loss"]
                    p[k][i] = keep
                    assert abs((up - dn) / 2 / h - grad[k][i]) < 1e-5, (k, i, (up - dn) / 2 / h, grad[k][i])
    finally:
        N.f32 = f32


def test_c_net_equals_numpy():
    """C 版的輸出、損失、梯度和 numpy 版相同。"""
    r = np.random.default_rng(3)
    env = VecEnv(1)
    x, g, m = [np.stack(q) for q in zip(*random_run(D.episode(START, 0, 1))[2][100:1100:5])]
    a = np.array([r.choice(np.flatnonzero(q)) for q in m])
    pa, pc = N.init(env.F, NF_GL, NSTOP, 64, 6, 1, 1.), N.init(env.F, NF_GL, NSTOP, 64, 1, 2, 1.)
    old, adv, tgt = N.log_probs(pa, x, g, m)[0][np.arange(len(a)), a] + r.normal(size=len(a)) * .2, r.normal(size=len(a)), r.normal(size=len(a))
    assert np.allclose(Q.log_probs(pa, x, g, m)[m], N.log_probs(pa, x, g, m)[0][m], atol=1e-3) and np.allclose(Q.value(pc, x, g), N.value(pc, x, g)[0], atol=1e-3)
    for (s, q), (s2, q2) in ((N.actor_grads(pa, x, g, m, a, old, adv, .2, .01), Q.actor_grads(pa, x, g, m, a, old, adv, .2, .01)), (N.critic_grads(pc, x, g, tgt), Q.critic_grads(pc, x, g, tgt))):
        assert all(abs(s[k] - s2[k]) < 1e-3 * (1 + abs(s[k])) for k in s)
        for k in q:
            assert np.abs(q[k] - q2[k]).max() <= 2e-3 * np.abs(q[k]).max() + 1e-6, (k, np.abs(q[k] - q2[k]).max(), np.abs(q[k]).max())


def test_gae_matches_definition():
    r = np.random.default_rng(1)
    n, rew, v, dt = 30, r.normal(size=30), r.normal(size=30), r.exponential(80, 30)
    gm = .5 ** (dt / 3600)
    d = rew + gm * np.r_[v[1:], 2.5] - v      # 2.5：切斷當下的 V
    want = [sum(np.prod(gm[k:j] * .95) * d[j] for j in range(k, n)) for k in range(n)]
    adv, ret = gae(rew, v, dt, 3600, .95, 2.5)
    assert np.allclose(adv, want) and np.allclose(ret, adv + v)


def test_rescale_keeps_values():
    s = new_state(Config(hidden=16))
    x, g, _ = VecEnv(1).reset([D.episode(START, 0, 1)])
    a = values(s, x, g)
    rescale(s, np.array([3., 9., -40.]))
    assert np.allclose(a, values(s, x, g), atol=1e-4) and s["sd"] > 5


def test_periods_do_not_overlap():
    assert max(D.TRAIN) < min(D.VAL) and max(D.VAL) < min(D.TEST) and len(set(D.TRAIN + D.VAL + D.TEST)) == 12


def test_rate_features():
    """未來 1、3、6、12 小時的淨流入，和 Python 另算的相同。"""
    env, r = VecEnv(1, True), D.rates()
    x, g, m = env.reset([D.episode(START, None, 2)])
    rng, st, cap = np.random.default_rng(0), np.array(W.cworld().stops[:NSTOP]), np.array(W.cworld().cap[:])
    for k in range(1500):
        t = env.times()[0] / 3600
        if k % 100 == 0:
            for q, H in enumerate((1, 3, 6, 12)):
                e = np.arange(int(t), int(t) + H + 1)
                w = np.minimum(e + 1, t + H) - np.maximum(e, t)
                want = np.clip(((r[1] - r[0])[:, e % 120] * w).sum(1)[st] / cap[st], -4, 4)
                assert np.allclose(x[0, :, 19 + q], want, atol=1e-4)
        env.step([int(rng.choice(np.flatnonzero(m[0])))])
        x, g, m = env.obs()


def test_resume_equals_uninterrupted():
    cfg = Config(updates=2, weeks=1, hidden=16, eval_every=1, minibatch=256)
    with tempfile.TemporaryDirectory() as d:
        quiet = lambda m: None
        a = train(cfg, d + "/a", quiet)
        train(cfg, d + "/b", quiet, stop_at=1)
        b = train(cfg, d + "/b", quiet)
    assert all(np.array_equal(a[n][k], b[n][k]) for n in ("actor", "critic") for k in a[n]) and a["steps"] == b["steps"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name, flush=True)
