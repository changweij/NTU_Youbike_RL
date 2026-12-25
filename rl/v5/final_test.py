"""python3 -m rl.v5.final_test <val|test> <輸出.json> greedy=<npz> M2=<npz> ...  輸出三種總通勤時間：人人都借得到／策略／不調度。"""
import ctypes as C
import json
import sys

from greedy_24h import train as T

from .env import W
from .evaluate import *

def main(which, out, specs):
    weeks, seeds = (D.VAL, range(10_000, 10_010)) if which == "val" else (D.TEST, range(1000, 1010))
    tag = [(w, s) for w in weeks for s in [None, *seeds]]
    eps = [D.episode(w, s) for w, s in tag]
    base, raw = base_costs(eps), np.array([s is None for _, s in tag])
    ideal = np.array([T.lib().ideal(C.byref(W.cworld()), e.students.ctypes.data_as(C.c_void_p), len(e.students)) for e in eps])
    res = {}
    for k, c in {"簡單規則": simple_rule}.items():
        res[k] = play(eps, c)
    for k, v in specs.items():
        if k == "greedy":
            p = T.make(*T.load(v))
            res[k] = [T.episode((e.students, e.bikes0), p) for e in eps]
        else:
            s, cfg = load(v)
            res[k] = rollout(VecEnv(len(eps)), eps, s["actor"], cfg=cfg)[2]
    n = np.array([len(e.students) for e in eps])
    H = lambda c, m: c[m].sum() / 3600
    print(f"{which} 原名單 {n[raw].sum():,} 人  人人借得到 {H(ideal, raw):,.0f} 小時  不調度 {H(base, raw):,.0f} 小時")
    js = dict(students=int(n[raw].sum()), ideal=ideal.tolist(), none=base.tolist(), tag=tag, policy={})
    g = np.array([q["cost"] for q in res["greedy"]])
    for k, r in res.items():
        c, d = np.array([q["cost"] for q in r]), None
        d = 100 * (g - c)[~raw] / base[~raw]
        print(f"{k:<10} {H(ideal, raw):,.0f} / {H(c, raw):,.0f} / {H(base, raw):,.0f}  省 {100 * (1 - c[raw].sum() / base[raw].sum()):.2f}%  重抽省 {100 * (1 - c[~raw].sum() / base[~raw].sum()):.2f}%  比 greedy {d.mean():+.2f}±{d.std(ddof=1) / len(d) ** .5:.2f} 贏 {(d > 0).sum()}/{len(d)}"
              f"  每週小時 {(c[raw] / 3600).round(0)}  搬/天 {np.mean([q['moved'] for q in r]) / 5:.0f}", flush=True)
        js["policy"][k] = c.tolist()
    json.dump(js, open(out, "w"), ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], dict(q.split("=") for q in sys.argv[3:]))
