"""用 numpy 手寫的 actor-critic 網路、PPO 損失的梯度與 Adam。

網路：obs → tanh(64) → tanh(64) → 兩個頭
- policy 頭：每個動作一個 logit
- value 頭：一個數，估計這個狀態之後的累計 reward
初始化照 CleanRL 的 PPO：正交初始化，隱藏層尺度 √2，policy 頭 0.01，value 頭 1。
"""
from __future__ import annotations

import numpy as np


def _orthogonal(rng, n_in, n_out, scale):
    a = rng.standard_normal((max(n_in, n_out), min(n_in, n_out)))
    q, r = np.linalg.qr(a)
    q = q * np.sign(np.diag(r))
    if n_in < n_out:
        q = q.T
    return scale * q[:n_in, :n_out]


def init_params(obs_dim, n_actions, hidden=64, seed=0):
    rng = np.random.default_rng(seed)
    return {
        "W1": _orthogonal(rng, obs_dim, hidden, np.sqrt(2)), "b1": np.zeros(hidden),
        "W2": _orthogonal(rng, hidden, hidden, np.sqrt(2)), "b2": np.zeros(hidden),
        "Wp": _orthogonal(rng, hidden, n_actions, 0.01), "bp": np.zeros(n_actions),
        "Wv": _orthogonal(rng, hidden, 1, 1.0), "bv": np.zeros(1),
    }


def forward(p, x):
    """x: (N, obs_dim)。回傳 logits (N, A)、value (N,)，以及反向傳播要用的中間值。"""
    h1 = np.tanh(x @ p["W1"] + p["b1"])
    h2 = np.tanh(h1 @ p["W2"] + p["b2"])
    logits = h2 @ p["Wp"] + p["bp"]
    v = (h2 @ p["Wv"] + p["bv"])[:, 0]
    return logits, v, (x, h1, h2)


def log_softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=1, keepdims=True))


def ppo_loss_and_grads(p, x, a, old_logp, adv, ret, clip=0.2, vf_coef=0.5, ent_coef=0.01):
    """PPO 的總損失 = clip 策略損失 + vf_coef × 價值損失 − ent_coef × 熵。回傳 (loss, 統計, 梯度)。"""
    n = x.shape[0]
    logits, v, (x, h1, h2) = forward(p, x)
    logp_all = log_softmax(logits)
    prob = np.exp(logp_all)
    logp = logp_all[np.arange(n), a]
    ratio = np.exp(logp - old_logp)
    t1 = ratio * adv
    t2 = np.clip(ratio, 1 - clip, 1 + clip) * adv
    pg_loss = -np.mean(np.minimum(t1, t2))
    v_loss = 0.5 * np.mean((v - ret) ** 2)
    ent = -(prob * logp_all).sum(axis=1)
    loss = pg_loss + vf_coef * v_loss - ent_coef * ent.mean()

    active = (t1 <= t2).astype(np.float64)
    dlogp = -active * ratio * adv / n
    onehot = np.zeros_like(prob)
    onehot[np.arange(n), a] = 1.0
    dlogits = dlogp[:, None] * (onehot - prob)
    dlogits += ent_coef * prob * (logp_all + ent[:, None]) / n
    dv = vf_coef * (v - ret) / n

    g = {}
    g["Wp"] = h2.T @ dlogits
    g["bp"] = dlogits.sum(axis=0)
    g["Wv"] = h2.T @ dv[:, None]
    g["bv"] = np.array([dv.sum()])
    dh2 = dlogits @ p["Wp"].T + dv[:, None] @ p["Wv"].T
    da2 = dh2 * (1 - h2 ** 2)
    g["W2"] = h1.T @ da2
    g["b2"] = da2.sum(axis=0)
    da1 = (da2 @ p["W2"].T) * (1 - h1 ** 2)
    g["W1"] = x.T @ da1
    g["b1"] = da1.sum(axis=0)

    stats = {"loss": loss, "pg_loss": pg_loss, "v_loss": v_loss, "entropy": ent.mean(),
             "approx_kl": np.mean((ratio - 1) - np.log(ratio)),
             "clipfrac": np.mean(np.abs(ratio - 1) > clip)}
    return loss, stats, g


def clip_grad_norm(g, max_norm):
    total = np.sqrt(sum(float((v ** 2).sum()) for v in g.values()))
    if total > max_norm:
        for k in g:
            g[k] = g[k] * (max_norm / (total + 1e-12))
    return total


class Adam:
    def __init__(self, params, lr=3e-4, betas=(0.9, 0.999), eps=1e-5):
        self.lr, self.b1, self.b2, self.eps = lr, betas[0], betas[1], eps
        self.m = {k: np.zeros_like(v) for k, v in params.items()}
        self.v = {k: np.zeros_like(v) for k, v in params.items()}
        self.t = 0

    def step(self, params, grads):
        self.t += 1
        for k in params:
            self.m[k] = self.b1 * self.m[k] + (1 - self.b1) * grads[k]
            self.v[k] = self.b2 * self.v[k] + (1 - self.b2) * grads[k] ** 2
            mh = self.m[k] / (1 - self.b1 ** self.t)
            vh = self.v[k] / (1 - self.b2 ** self.t)
            params[k] -= self.lr * mh / (np.sqrt(vh) + self.eps)
