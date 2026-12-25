"""naive greedy 的評分。python3 -m greedy_naive.evaluate <check|val|test>。世界沿用 greedy_24h/fast.c，只把決策換成 naive.h。"""
import ctypes as C
import os
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np

from greedy_24h import fast as F

HERE = Path(__file__).resolve().parent


def build():
    s = (F.HERE / "fast.c").read_text()
    a, b = '#include "policy.h"\n', "c = decide(&o, S->pol"
    assert s.count(a) == 1 and s.count(b) == 1
    src, so = HERE / ".naive_build.c", HERE / f"libnaive-{platform.system()}-{platform.machine()}.bin"
    src.write_text(s.replace(a, f'#include "{F.HERE}/policy.h"\n#include "{HERE}/naive.h"\n').replace(b, "c = naive(&o, S->pol"))
    subprocess.run(["cc", "-O3", "-march=native", "-ffp-contract=off", "-shared", "-fPIC", "-w", "-o", f"{so}.tmp", str(src), "-lm"], check=True)
    os.replace(f"{so}.tmp", so)
    L = C.CDLL(str(so))
    L.build_val.argtypes = [C.c_void_p] * 5 + [C.c_double, C.c_double, C.c_void_p]
    L.ideal.restype = C.c_double
    return L


L = build()
F.lib = lambda: L
from greedy_24h import evaluate as E          # noqa: E402

G, any_policy = F.G, E.make(*E.load(F.HERE / "policy_final.npz"))      # naive 不會用到，只是「有策略」的標記

if __name__ == "__main__":
    what = sys.argv[1]
    if what == "check":
        E.check(any_policy, [(G.TRAIN[2], 1)])
    else:
        ws = G.VAL if what == "val" else G.TEST
        for name, seeds in (("原名單", [None]), ("重抽", range(1000, 1010))):
            d = [F.encode(w, s) for s in seeds for w in ws]
            r = [F.episode(e, any_policy) for e in d]
            i, n, z = (np.array(q) / 3600 for q in ([F.ideal(e) for e in d], [q["cost"] for q in r], [F.episode(e, None)["cost"] for e in d]))
            print(f"{name} {sum(len(e[0]) for e in d):,} 人  {i.sum():,.0f} / {n.sum():,.0f} / {z.sum():,.0f}  省 {100 * (1 - n.sum() / z.sum()):.2f}%  各週 {(100 * (1 - n / z)).round(2)[:4]}  搬/天 {np.mean([q['moved'] for q in r]) / 5:.0f}  km/天 {np.mean([q['km'] for q in r]) / 5:.0f}")
            if name == "原名單":
                lg = F.episode(d[0], any_policy, log=True)["log"]
                h = (lg[:, 0] % 86400 // 3600).astype(int)
                print("  等待占決策的比例（各小時）", [round(float((lg[h == q, 2] == 3).mean()), 2) for q in range(24)])
