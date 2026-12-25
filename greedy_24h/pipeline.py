"""完整訓練流程：一次從零開始的訓練，和把兩次結果取平均。

    python3 -m greedy_24h.pipeline run <種子> <輸出資料夾>
    python3 -m greedy_24h.pipeline mix <a.npz> <b.npz> <a 的權重> <輸出.npz>
"""
import sys

from .train import *

NAMES = ["hl", "kE", "kF", "a0", "a1", "a2", "b", "mid", "tau0", "d2", "t2", "resv", "thr", "stick", "fe", "fs", "pn"]


def run(seed, out, n=192, gens=12, iters=(14, 7, 7)):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    data, val = train_set(n), val_set(6)
    base, v0 = costs(data, None), costs(val, None)

    def keep(name, tab, th):
        v = pct(costs(val, make(tab, th)), v0)
        save(out / f"{name}.npz", tab, th, val=v)
        print(f"{name} VAL {v:.3f}", flush=True)

    # 1. 用不調度的統計建第一版價值表，再用自己的統計更新 5 次
    tab, th = tables(collect(data[:32], None)), dict(DEF)
    for r in range(5):
        new = tables(collect(data[:32], make(tab, th)))
        tab = new if r == 0 else [.5 * a + .5 * b for a, b in zip(tab, new)]
    keep("0_tables", tab, th)
    # 2. 調公式參數 → 各站 × 4 時段 → 再調 → 各站 × 24 小時 → 再調
    def stage(name, tab, th, periods, sched, pairs, sig, s):
        d, st, hist = np.zeros((4, periods, NS + 1)), None, []
        for r, lr in enumerate(sched):
            d, st = station_es(tab, th, data, base, gens, pairs, 2, sig, lr, s + r, d, st)
            hist.append(d.copy())
            keep(f"{name}_{r}", scale(tab, d), th)
        return hist
    th = tune(tab, th, NAMES, data, base, iters[0], 8, seed, .6)
    keep("1_params", tab, th)
    tab = scale(tab, stage("2_stations", tab, th, 4, (.25, .25, .25, .2), 16, .25, seed + 100)[-1])
    th = tune(tab, th, NAMES, data, base, iters[1], 8, seed + 1, .35)
    keep("3_params", tab, th)
    tab = scale(tab, np.mean(stage("4_hours", tab, th, 24, (.25, .2, .2, .15), 16, .2, seed + 200)[-2:], 0))
    th = tune(tab, th, NAMES, data, base, iters[2], 8, seed + 2, .25)
    keep("5_params", tab, th)


def mix(a, b, w, out):
    """兩次獨立訓練取平均：代價、借還率和取對數的參數用幾何平均，其他用算術平均。kE、kF 先乘進代價表。"""
    X, W, tab = [load(a), load(b)], (w, 1 - w), []
    for q in range(6):
        A = [t[q] * (th["kE"] if q == 2 else th["kF"] if q == 3 else 1) for t, th in X]
        tab.append(np.ascontiguousarray(np.exp(sum(u * np.log(np.maximum(x, 1e-9)) for u, x in zip(W, A))) if q < 4 else sum(u * x for u, x in zip(W, A))))
    th = {k: float(np.exp(sum(u * np.log(x[1][k]) for u, x in zip(W, X))) if k in SPACE and SPACE[k][3] else sum(u * x[1][k] for u, x in zip(W, X))) for k in DEF}
    th["kE"] = th["kF"] = 1.
    save(out, tab, th, source=f"{Path(a).name}:{Path(b).name} = {w:.4f}:{1 - w:.4f}")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]), sys.argv[3])
    else:
        mix(sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5])
