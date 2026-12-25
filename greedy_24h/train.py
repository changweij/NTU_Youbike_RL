"""自我訓練的零件：統計缺車／滿位代價 → 價值表 → 搜尋參數與各站係數。一個回合 = 一個上班週。

訓練 3/3–4/25 的 8 週，驗證 4/28、5/5 兩週。測試週 5/12、5/19 這個檔案不會用到。
"""
from __future__ import annotations

import json
import queue
import threading
import time

from .fast import *

DEF = dict(hl=2600., kE=1., kF=1.5, a0=0., a1=0., a2=0., b=0., mid=.5, tau0=60., d2=.8, t2=.6, resv=1., thr=0., wait=60., stick=1.2, m2=6.,
           fe=1., fs=500., m3=0., pn=1., hl2=14400., w2=0.)   # w2：長期價值表（半衰期 hl2）的比重，讓夜間會為早上準備
# 搜尋的參數：(尺度, 下限, 上限, 是否取對數)
SPACE = {"hl": (.4, 300, 60000, 1), "kE": (.25, .05, 20, 1), "kF": (.25, .05, 20, 1), "a0": (20, -600, 1000, 0), "a1": (20, -600, 1000, 0),
         "a2": (20, -600, 1000, 0), "b": (1, 0, 50, 0), "mid": (.15, 0, 1, 0), "tau0": (30, -40, 900, 0), "d2": (.2, 0, 2, 0), "t2": (.2, 0, 2, 0),
         "resv": (.2, 0, 1.5, 0), "thr": (.1, -5, 20, 0), "stick": (.15, .3, 5, 1), "fe": (.3, 0, 3, 0), "fs": (.5, 10, 20000, 1),
         "pn": (.2, 0, 2, 0), "hl2": (.4, 3600, 60000, 1), "w2": (.1, 0, 1, 0)}


def train_set(n, start=0):
    return pmap(lambda i: encode(G.TRAIN[i % len(G.TRAIN)], 1_000_000 + i), range(start, start + n))


def val_set(k=10):
    return pmap(lambda x: encode(*x), [(d, 10_000 + j) for j in range(k) for d in G.VAL])


def costs(data, p, **kw):
    return np.array(pmap(lambda e: episode(e, p, **kw)["cost"], data))


def collect(data, p):
    def f(e):
        s = CStats()
        episode(e, p, s)
        return s
    out = pmap(f, data)
    t = {k: sum(np.ctypeslib.as_array(getattr(o, k)) for o in out) for k in STATS + ("ok",)}
    t["days"] = len(data) * G.DAYS
    return t


def smooth(a):
    p = np.pad(a, ((0, 0), (1, 1)), mode="wrap")
    return .25 * p[:, :-2] + .5 * p[:, 1:-1] + .25 * p[:, 2:]


def tables(t, m=20.):
    """統計 → (到車率, 借車率, 缺車代價, 滿位代價, 累計借車, J 的逐時修正)。代價往站平均、再往全體平均收縮。"""
    T = t["days"] * 900.
    def cost(c, n):
        g = c.sum() / max(n.sum(), 1)
        s = (c.sum(1) + m * g) / (n.sum(1) + m)
        return (smooth(c) + m * s[:, None]) / (smooth(n) + m)
    return [np.ascontiguousarray(x, np.float64) for x in
            (smooth(t["nr"] + t["fr"]) / T, smooth(t["nb"]) / T, cost(t["cb"], t["fb"]), cost(t["cr"], t["fr"]),
             np.concatenate([[0], np.cumsum(t["ok"]) / t["days"]]), np.zeros((2, NBIN)))]


_vals, _tmp = {}, threading.local()


def make(tab, th, key=None, buf=None):
    """key：同一份 tab 的名字，給了就快取價值表（只跟 tab 和 hl 有關）。buf：重複使用的價值表記憶體（一個約 18 MB）。"""
    c = {k: {**DEF, **th}[k] for k in DEF}
    k = (key, c["hl"], c["hl2"], c["w2"])
    long = c.pop("w2"), c.pop("hl2")
    vs = _vals.get(k) if key else None
    if vs is None:
        vs = buf or [CVal() for _ in FL]
        for f, v in zip(FL, vs):
            lib().build_val(C.byref(cworld()), *[x.ctypes.data for x in tab[:4]], c["hl"], f, C.byref(v))
            if long[0]:
                u = _tmp.__dict__.setdefault("v", CVal())
                lib().build_val(C.byref(cworld()), *[x.ctypes.data for x in tab[:4]], long[1], f, C.byref(u))
                x = np.arange(NGRID) * 300 / 3600                 # 只在夜間混入：22 點到 6 點全混，前後各 1 小時漸變
                w = (long[0] * np.clip(np.maximum(x - 21, 7 - x), 0, 1)).astype(np.float32)[:, None]
                for q in "EF":
                    y, z = np.ctypeslib.as_array(getattr(v, q)), np.ctypeslib.as_array(getattr(u, q))
                    y += w * (z - y)
        if key:
            _vals[k] = vs
    p = CPolicy(CTheta(**c), (C.POINTER(CVal) * 3)(*[C.pointer(v) for v in vs]))
    p._keep = vs
    np.ctypeslib.as_array(p.up)[:], np.ctypeslib.as_array(p.dn)[:] = tab[0], tab[1]
    p.cum[:] = tab[4].tolist()
    np.ctypeslib.as_array(p.aj)[:] = tab[5]
    return p


def pct(c, c0):
    return 100 * (1 - c.sum() / c0.sum())


def save(path, tab, th, **info):
    np.savez(path, up=tab[0], dn=tab[1], ce=tab[2], cf=tab[3], cum=tab[4], aj=tab[5], theta=json.dumps({**DEF, **th}),
             info=json.dumps(info), demand=G.NAME, demand_sha=G.sha())


def load(path):
    z = np.load(path)
    if str(z["demand"]) != G.NAME or str(z["demand_sha"]) != G.sha():
        raise ValueError(f"{path} 是用別的需求模型訓練的（{z['demand']} {z['demand_sha']}）")
    return [np.ascontiguousarray(z[k]) for k in ("up", "dn", "ce", "cf", "cum", "aj")], json.loads(str(z["theta"]))


def cma(f, x0, names, iters, lam=14, sigma=.5, seed=0):
    """標準 CMA-ES（Hansen），在標準化座標上最小化 f(參數串列, 代數)。"""
    rng = np.random.default_rng(seed); n = len(names); mu = lam // 2
    w = np.log(mu + .5) - np.log(np.arange(1, mu + 1)); w /= w.sum(); me = 1 / (w ** 2).sum()
    cc = (4 + me / n) / (n + 4 + 2 * me / n); cs = (me + 2) / (n + me + 5); c1 = 2 / ((n + 1.3) ** 2 + me)
    cm = min(1 - c1, 2 * (me - 2 + 1 / me) / ((n + 2) ** 2 + me)); ds = 1 + 2 * max(0, np.sqrt((me - 1) / (n + 1)) - 1) + cs
    chi = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
    def dec(z):
        o = {}
        for k, v in zip(names, z):
            s, lo, hi, lg = SPACE[k]; o[k] = float(np.clip(x0[k] * np.exp(s * v) if lg else x0[k] + s * v, lo, hi))
        return o
    m, Cm, ps, pc = np.zeros(n), np.eye(n), np.zeros(n), np.zeros(n)
    for it in range(iters):
        d2, B = np.linalg.eigh(Cm); D = np.sqrt(np.maximum(d2, 1e-12))
        z = m + sigma * (rng.standard_normal((lam, n)) * D) @ B.T
        o = np.argsort(f([dec(q) for q in z], it)); m0 = m
        Y = (z[o[:mu]] - m0) / sigma; yw = w @ Y; m = m0 + sigma * yw
        ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * me) * (B @ ((B.T @ yw) / D))
        hs = np.linalg.norm(ps) / np.sqrt(1 - (1 - cs) ** (2 * it + 2)) < (1.4 + 2 / (n + 1)) * chi
        pc = (1 - cc) * pc + hs * np.sqrt(cc * (2 - cc) * me) * yw
        Cm = (1 - c1 - cm) * Cm + c1 * np.outer(pc, pc) + cm * (Y.T * w) @ Y
        sigma *= np.exp(cs / ds * (np.linalg.norm(ps) / chi - 1))
    return dec(m)


def tune(tab, th, names, data, base, iters, batch, seed=0, sigma=.5, lam=14):
    """同一代所有候選用同一批回合。沒在搜尋的參數帶目前的值。"""
    rng = np.random.default_rng(seed + 77); th = {**DEF, **th}
    def f(ths, it):
        ix = rng.choice(len(data), batch, replace=False)
        ps = [make(tab, {**th, **t}) for t in ths] if "hl" in names else [make(tab, {**th, **t}, key="tune%d" % id(tab)) for t in ths]
        r = pmap(lambda a: episode(data[a[1]], ps[a[0]])["cost"], [(j, i) for j in range(len(ths)) for i in ix])
        return np.array(r).reshape(len(ths), -1).sum(1) / base[ix].sum()
    r = {**th, **cma(f, th, names, iters, lam=lam, sigma=sigma, seed=seed)}
    _vals.clear()
    return r


def score(jobs, th, data, base):
    """jobs：(tab, 回合編號串列)。回傳每個 tab 的平均成本比（%，越低越好）。同一條執行緒重複用同一塊價值表。"""
    free = queue.SimpleQueue()
    for _ in range(THREADS):
        free.put([CVal() for _ in FL])
    def one(j):
        buf = free.get()
        p = make(j[0], th, buf=buf)
        r = 100 * np.mean([episode(data[i], p)["cost"] / base[i] for i in j[1]])
        free.put(buf)
        return r
    return np.array(pmap(one, jobs))


def station_es(tab, th, data, base, gens, pairs, batch, sig, lr, seed, d, state=None, norm="each", shared=False):
    """各站各時段的修正 exp(δ)，用成對的 evolution strategies 學 δ。

    d 的形狀是 (4, 時段, 80)。4 種依序是缺車代價、滿位代價、到車率、借車率；前 79 欄是站。
    第 80 欄的前兩種是貨車車輛價值 J 的 a、b 修正，單位分別是 60 秒和 0.5。
    state 是動量，接著學時傳回來。norm="each" 是 Adam，"all" 只用一個共同尺度。shared：同一時段所有站用同一個修正。回傳 (新的 d, state)。"""
    rng = np.random.default_rng(seed); d = d.copy(); m, v, k0 = state or (np.zeros_like(d), np.zeros_like(d), 0)
    for k in range(k0 + 1, k0 + gens + 1):
        E = rng.standard_normal((pairs,) + d.shape[:2] + (1 if shared else d.shape[2],)) * np.ones(d.shape[2])
        ix = [rng.choice(len(data), batch, replace=False) for _ in range(pairs)]
        r = score([(scale(tab, d + z * sig * E[j]), ix[j]) for j in range(pairs) for z in (1, -1)], th, data, base)
        g = np.tensordot((r[::2] - r[1::2]) / (2 * sig), E, 1) / pairs
        m = .9 * m + .1 * g; v = .95 * v + .05 * (g * g if norm == "each" else (g * g).mean())
        d -= lr * .2 * (m / (1 - .9 ** k)) / (np.sqrt(v / (1 - .95 ** k)) + 1e-8)
    return d, (m, v, k0 + gens)


def scale(tab, d):
    P = d.shape[1]; x = (np.arange(NBIN) + .5) / NBIN * P - .5
    i = np.floor(x).astype(int); f = x - i; i, j = i % P, (i + 1) % P   # 午夜接回 0 點
    e = np.exp(d[:, i] * (1 - f)[None, :, None] + d[:, j] * f[None, :, None]).transpose(0, 2, 1)
    x = d[:2, i, NS] * (1 - f) + d[:2, j, NS] * f
    g = [np.ascontiguousarray(tab[q] * e[k][:NS]) for q, k in ((0, 2), (1, 3), (2, 0), (3, 1))]
    return g + [tab[4], tab[5] + x * [[60.], [.5]]]
