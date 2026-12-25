"""從一次訓練的結果接著練：公式參數（含夜間長期價值）→ 各站 × 24 小時 → 公式參數。

    python3 -m greedy_24h.refine <起點.npz> <種子> <輸出資料夾>
"""
import sys

from .pipeline import *


def refine(src, seed, out, n=192):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    data, val = train_set(n, 10_000 * seed), val_set(6)
    base, v0 = costs(data, None), costs(val, None)

    def keep(name, tab, th):
        v = pct(costs(val, make(tab, th)), v0)
        save(out / f"{name}.npz", tab, th, val=v)
        print(f"{name} VAL {v:.3f}", flush=True)

    tab, th = load(src)
    th = {**DEF, **th} if json.loads(json.dumps(th)).get("w2") else {**DEF, **th, "hl2": 7200., "w2": .2}
    names = NAMES + ["hl2", "w2"]
    keep("0_start", tab, th)
    th = tune(tab, th, names, data, base, 10, 8, seed, .3)
    keep("1_params", tab, th)
    d, st, hist = np.zeros((4, 24, NS + 1)), None, []
    for r, lr in enumerate((.2, .2, .15, .1)):
        d, st = station_es(tab, th, data, base, 12, 16, 3, .2, lr, seed + 50 + r, d, st)
        hist.append(d.copy())
        keep(f"2_hours_{r}", scale(tab, d), th)
    tab = scale(tab, np.mean(hist[-2:], 0))
    th = tune(tab, th, names, data, base, 7, 8, seed + 2, .2)
    keep("3_params", tab, th)


if __name__ == "__main__":
    refine(sys.argv[1], int(sys.argv[2]), sys.argv[3])
