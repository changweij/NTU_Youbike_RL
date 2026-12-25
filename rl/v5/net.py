"""actor 與 critic：每站共用同一組權重，numpy 手寫反向傳播。

    h1 = relu(x_s Wx + e_s + g Wg + b1)          x_s：站的特徵；e_s：這站自己的可學向量；g：全域特徵
    c  = 各站 h1 的平均
    h2 = relu(h1 W2 + c Wc + b2)
    actor：logits_s = h2 W3 + b3（每站 6 個動作），等待的 logit = mean(h2)·w4 + g·w5 + b4
    critic：V = mean(h2 W3) + mean(h2)·w4 + g·w5 + b4（輸出是標準化後的值）

e_s 是唯一分站的參數，讓網路記得「這站平常怎麼變」；其他經驗全部站共用。
"""
from __future__ import annotations

import numpy as np

f32 = np.float32


def init(F, Gd, S, H, out, seed, out_scale):
    r = np.random.default_rng(seed)
    he = lambda a, b, s=1.: (r.standard_normal((a, b)) * s * np.sqrt(2 / a)).astype(f32)
    z = lambda *a: np.zeros(a, f32)
    return dict(Wx=he(F, H), Es=(r.standard_normal((S, H)) * .1).astype(f32), Wg=he(Gd, H, .7), b1=z(H), W2=he(H, H), Wc=he(H, H, .5), b2=z(H),
                W3=he(H, out, out_scale), b3=z(out), w4=he(H, 1, out_scale), w5=he(Gd, 1, out_scale), b4=z(1))


def forward(p, x, g):
    B, S, F = x.shape
    a1 = (x.reshape(-1, F) @ p["Wx"]).reshape(B, S, -1)
    a1 += p["Es"]
    a1 += (g @ p["Wg"] + p["b1"])[:, None]
    h1 = np.maximum(a1, 0, out=a1)
    c = h1.mean(1)
    a2 = (h1.reshape(B * S, -1) @ p["W2"]).reshape(B, S, -1)
    a2 += (c @ p["Wc"] + p["b2"])[:, None]
    h2 = np.maximum(a2, 0, out=a2)
    m = h2.mean(1)
    st = (h2.reshape(B * S, -1) @ p["W3"]).reshape(B, S, -1) + p["b3"]
    return st, (m @ p["w4"] + g @ p["w5"] + p["b4"])[:, 0], (x, g, h1, c, h2, m)


def backward(p, cache, dst, dgl):
    """dst = ∂loss/∂st (B, S, out)，dgl = ∂loss/∂gl (B,)。"""
    x, g, h1, c, h2, m = cache
    B, S, F = x.shape
    H, d = h1.shape[2], dgl[:, None]
    q = {"W3": h2.reshape(-1, H).T @ dst.reshape(B * S, -1), "b3": dst.sum((0, 1)), "w4": m.T @ d, "w5": g.T @ d, "b4": d.sum(0)}
    e2 = (dst.reshape(B * S, -1) @ p["W3"].T).reshape(B, S, H)
    e2 += (d @ p["w4"].T / S)[:, None]
    e2 *= h2 > 0
    s2 = e2.sum(1)
    q["W2"], q["Wc"], q["b2"] = h1.reshape(-1, H).T @ e2.reshape(-1, H), c.T @ s2, s2.sum(0)
    e1 = (e2.reshape(-1, H) @ p["W2"].T).reshape(B, S, H)
    e1 += (s2 @ p["Wc"].T / S)[:, None]
    e1 *= h1 > 0
    s1 = e1.sum(1)
    q["Wx"], q["Es"], q["Wg"], q["b1"] = x.reshape(-1, F).T @ e1.reshape(-1, H), e1.sum(0), g.T @ s1, s1.sum(0)
    return q


def log_probs(p, x, g, mask):
    st, gl, cache = forward(p, x, g)
    z = np.concatenate([st.reshape(len(x), -1), gl[:, None]], 1)
    z = np.where(mask, z, f32(-1e9))
    z -= z.max(1, keepdims=True)
    return z - np.log(np.exp(z).sum(1, keepdims=True)), cache


def actor_grads(p, x, g, mask, a, old, adv, clip, ent_coef):
    """損失 = −mean(min(ratio·A, clip(ratio)·A)) − ent_coef·熵。回傳 (統計, 梯度)。"""
    n, i = len(a), np.arange(len(a))
    lp, cache = log_probs(p, x, g, mask)
    pr = np.exp(lp)
    lr = lp[i, a] - old
    ratio = np.exp(lr)
    t1, t2 = ratio * adv, np.clip(ratio, 1 - clip, 1 + clip) * adv
    plp = np.where(mask, pr * lp, 0)
    ent = -plp.sum(1)
    w = np.where(t1 <= t2, -t1, 0) / n                   # ∂loss/∂logπ(a)
    dz = -pr * w[:, None]
    dz[i, a] += w
    dz += ent_coef / n * (plp + pr * ent[:, None])
    dz = dz.astype(f32)
    q = backward(p, cache, dz[:, :-1].reshape(n, x.shape[1], -1), dz[:, -1])
    pg = -np.minimum(t1, t2).mean()
    return dict(loss=pg - ent_coef * ent.mean(), pg_loss=pg, entropy=ent.mean(), kl=(ratio - 1 - lr).mean(), clipfrac=(np.abs(ratio - 1) > clip).mean()), q


def value(p, x, g):
    st, gl, cache = forward(p, x, g)
    return st[:, :, 0].mean(1) + gl, cache


def critic_grads(p, x, g, target):
    """損失 = ½·mean((V − 目標)²)。"""
    v, cache = value(p, x, g)
    d = ((v - target) / len(v)).astype(f32)
    q = backward(p, cache, np.repeat(d[:, None, None] / x.shape[1], x.shape[1], 1), d)
    return dict(loss=.5 * np.mean((v - target) ** 2)), q


class Adam:
    def __init__(self, p, eps=1e-5):
        self.m, self.v, self.t, self.eps = {k: np.zeros_like(x) for k, x in p.items()}, {k: np.zeros_like(x) for k, x in p.items()}, 0, eps

    def step(self, p, q, lr, max_norm):
        """先把梯度範數裁到 max_norm。回傳裁切前的範數。"""
        norm = float(np.sqrt(sum(float((x ** 2).sum()) for x in q.values())))
        c = min(1., max_norm / (norm + 1e-12))
        self.t += 1
        a = lr * np.sqrt(1 - .999 ** self.t) / (1 - .9 ** self.t)
        for k in p:
            x = q[k] * f32(c)
            self.m[k] += f32(.1) * (x - self.m[k])
            self.v[k] += f32(.001) * (x * x - self.v[k])
            p[k] -= (a * self.m[k] / (np.sqrt(self.v[k]) + self.eps)).astype(f32)
        return norm
