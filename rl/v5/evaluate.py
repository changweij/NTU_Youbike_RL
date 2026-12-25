"""v5 的評估。用法（在 repo 根目錄）：

    python3 -m rl.v5.evaluate val  <best.npz>     驗證的兩個上班週（2025-04-28、05-05 起）
    python3 -m rl.v5.evaluate test <best.npz>     測試的兩個上班週（2025-05-12、05-19 起），策略定案後才跑

推論時網路凍結，取機率最高的動作，只用 actor。節省 % = 1 − 策略成本 ÷ 不調度成本。
每週用 2 個種子，只差整點之內的時刻。只有兩個不同的週，所以各回合的差異不能當成對其他週的信賴區間。
"""
import sys

from .ppo import *

SPANS = {"val": (D.VAL, 10_000), "test": (D.TEST, 1_000)}


def simple_rule(x, g, m):
    """和 sim.control.simple_rule 同一個想法：空車去車最多的站裝，有車去最空的站卸。只能用 4、9、14 輛。"""
    bikes = x[:, 0] * x[:, 3] * 50
    put = x[0, 15] > 0
    ok = m[:-1].reshape(-1, NQ)[:, 3:] if put else m[:-1].reshape(-1, NQ)[:, :3]
    score = np.where(ok.any(1), -x[:, 0] if put else bikes, -np.inf)
    s = int(score.argmax())
    return s * NQ + (3 if put else 0) + int(np.flatnonzero(ok[s])[-1]) if ok.any() else len(m) - 1


def random_rule(rng):
    return lambda x, g, m: int(rng.choice(np.flatnonzero(m)))


def play(episodes, choose, use_rates=True, trucks=4):
    """choose：actor 參數，或 (x, g, mask) → 動作 的函式。"""
    env = VecEnv(len(episodes), use_rates, trucks)
    if isinstance(choose, dict):
        return rollout(env, episodes, choose)[2]
    x, g, m = env.reset(episodes)
    while env.live:
        ids, _, _, cut = env.step([choose(*q) for q in zip(x, g, m)])
        for i in ids[cut]:
            env.finish(i)
        x, g, m = env.obs()
    return [env.info(i) for i in range(len(episodes))]


def line(name, info, base):
    c = np.array([q["cost"] for q in info])
    s, n = 100 * (1 - c / base), sum(q["students"] for q in info)
    print(f"{name:<10} 省 {100 * (1 - c.sum() / base.sum()):6.2f}%（各回合 {np.round(s, 2)}）  平均通勤 {c.sum() / n / 60:.3f} 分  "
          f"搬車/天 {np.mean([q['moved'] for q in info]) / 5:.0f}  km/天 {np.mean([q['km'] for q in info]) / 5:.0f}", flush=True)


def main(which, path):
    s, cfg = load(path)
    span, s0 = SPANS[which]
    eps = [D.episode(w, j) for j in [None, s0, s0 + 1] for w in span]
    base = base_costs(eps, cfg.trucks)
    res = {"不調度": [dict(cost=c, moved=0, km=0) for c in base], "隨機": play(eps, random_rule(np.random.default_rng(0)), trucks=cfg.trucks),
           "簡單規則": play(eps, simple_rule, trucks=cfg.trucks), "PPO": play(eps, s["actor"], cfg.use_rates, cfg.trucks)}
    res["上限"] = [dict(q, cost=q["ideal"], moved=0, km=0) for q in res["PPO"]]
    print(f"{which} {span} 兩個上班週，需求 {D.NAME}，設定 half_life={cfg.half_life:.0f} 秒 use_rates={cfg.use_rates}，第 {s['update']} 次 iteration")
    for k, v in res.items():
        for q, e in zip(v, eps):
            q["students"] = len(e.students)
        line(k, v, base)
    return res


if __name__ == "__main__":
    main(*sys.argv[1:3])
