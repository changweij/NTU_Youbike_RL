"""greedy_24h 的評估。用法（在 final project/ 底下）：

    python3 -m greedy_24h.evaluate val   <policy.npz>    驗證 2 週 × 10 種子
    python3 -m greedy_24h.evaluate test  <policy.npz>    測試 2 週 × 10 種子，策略定案後才跑
    python3 -m greedy_24h.evaluate check <policy.npz>    把貨車指令送進官方 sim.world.World 重播一整週，逐項核對
"""
import sys

from sim.world import OUTSIDE, StudentSpec

from .train import *

SEEDS = {"val": range(10_000, 10_010), "test": range(1000, 1010)}


def report(name, eps, p):
    data = pmap(lambda e: encode(*e), eps)
    c0, r = costs(data, None), pmap(lambda e: episode(e, p), data)
    c, cap, n = np.array([x["cost"] for x in r]), np.array(pmap(ideal, data)), sum(len(e[0]) for e in data)
    out = dict(saving=pct(c, c0), cap=pct(cap, c0), min_none=c0.sum() / n / 60, min_policy=c.sum() / n / 60,
               moved_day=np.mean([q["moved"] for q in r]) / G.DAYS, km_day=np.mean([q["km"] for q in r]) / G.DAYS, episodes=len(data))
    print(name, {k: round(float(v), 3) for k, v in out.items()})
    for w in dict.fromkeys(e[0] for e in eps):
        x = np.array([100 * (1 - a / b) for e, a, b in zip(eps, c, c0) if e[0] == w])
        print(f"  {w} 週 省 {x.mean():.2f}%  種子間標準差 {x.std(ddof=1) if len(x) > 1 else 0:.2f}", flush=True)
    return out, c, c0


def replay(monday, seed, log):
    """在官方世界照 log 開貨車。決策時刻對不上就報錯。"""
    t, o, d, b0 = G.week(monday, seed)
    cfg, side = ntu.config(t0=0.0, t1=G.DAYS * G.DAY, bikes0=tuple(b0.tolist()), riders="fastest"), lambda s: OUTSIDE if s == NS else int(s)
    w, st = World(cfg, [StudentSpec(float(a), side(b), side(c), "app") for a, b, c in zip(t, o, d)]), cfg.stations
    far = {s: drive_to(cfg, st[s].node) for s in range(NS) if st[s].node is not None}
    def step(i, g):
        n = w.vehicles[i].node
        ends = ((e, cfg.edges[e].v if cfg.edges[e].u == n else cfg.edges[e].u) for e in w.adj[n])
        return "EDGE", min((cfg.edges[e].length_m + far[g][m], e) for e, m in ends)[1]
    todo, goal = {i: [r for r in log if r[1] == i] for i in range(4)}, {}
    while True:
        ready = w.advance()
        if not ready:
            return w
        for i in ready:
            g = goal.get(i)
            if g is not None and w.vehicles[i].node != st[g].node:
                w.command(i, step(i, g))
                continue
            goal[i] = None
            t, _, c, a, k = todo[i].pop(0)
            if abs(t - w.t) > 1e-6:
                raise AssertionError(f"決策時刻不同：{t} {w.t}")
            if c == 0:
                goal[i] = int(a)
                w.command(i, step(i, int(a)))
            else:
                w.command(i, ("WAIT", float(k)) if c == 3 else ("LOAD" if c == 1 else "UNLOAD", int(a), int(k)))


def check(p, eps):
    for day, seed in eps:
        r = episode(encode(day, seed), p, log=True)
        w = replay(day, seed, r["log"])
        c = sum(s.done_t - s.spec.t for s in w.students)
        ok = (abs(c - r["cost"]) < 1e-3 and sum(v.moved for v in w.vehicles) == r["moved"] and list(w.bikes) == list(r["bikes"])
              and abs(sum(v.meters for v in w.vehicles) / 1000 - r["km"]) < 1e-6)
        print(day, seed, f"官方 {c:.3f}  C 版 {r['cost']:.3f}  搬 {r['moved']:.0f}  {r['km']:.2f} km", "OK" if ok else "DIFF", flush=True)
        if not ok:
            raise SystemExit(1)


if __name__ == "__main__":
    what, p = sys.argv[1], make(*load(sys.argv[2]))
    if what == "check":
        check(p, [(G.TRAIN[2], 1), (G.TRAIN[4], 2)])
    else:
        o, c, c0 = report(what.upper(), [(w, s) for s in SEEDS[what] for w in getattr(G, what.upper())], p)
        if what == "test":
            (HERE / "results_test.json").write_text(json.dumps(dict(summary={k: float(v) for k, v in o.items()}, demand_sha=G.sha(), cost=c.tolist(), no_dispatch=c0.tolist()), indent=1))
