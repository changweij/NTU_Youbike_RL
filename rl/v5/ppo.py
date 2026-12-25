"""v3 PPO。一次 iteration = 抽 weeks 個不同的上班週，各自獨立模擬（每週是週一 00:00 到週五 24:00 不中斷）→ 算 GAE → 更新 actor、critic。

GAE 沿共同時間線算（下一步是任何一台車的下一次決策），折扣按實際秒數：
    γ_k = 0.5^(Δt_k / half_life)
    δ_k = r_k + γ_k V(s_{k+1}) − V(s_k)       最後一步的 s_{k+1} 是切斷當下的狀態，照樣用 V 接上
    A_k = δ_k + γ_k λ A_{k+1}，critic 的目標 = A_k + V(s_k)
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import fastnet as Q
from . import net as N
from . import demand as D
from .env import NF_GL, NQ, NSTOP, VecEnv, W


@dataclass
class Config:
    updates: int = 400
    weeks: int = 3               # 一次 iteration 用幾個上班週，每週從週一零點的真實車數開始
    trucks: int = 4
    epochs: int = 4
    minibatch: int = 2048
    lr: float = 5e-4             # 線性降到 10%
    half_life: float = 21600.    # 6 小時：凌晨 2 點搬車，早上 8 點的好處還算一半
    lam: float = .95
    clip: float = .2
    target_kl: float = .02       # 小批次的 KL 超過 1.5 倍就結束這次 actor 更新
    ent: float = .01             # 線性降到 0
    max_norm: float = 1.
    hidden: int = 64
    use_rates: bool = True       # 觀測多給各站平均借還率（和 greedy 知道的相同）
    resample: bool = True        # True：每次重抽學生；False：固定用原名單
    actor_lr: float = 0.         # actor 自己的學習率，0 = 和 lr 相同。模仿起步時要小，不然會把學到的沖掉
    freeze: int = 0              # 前幾次更新只練 critic（模仿起步時，先讓 critic 認識這個策略）
    init: str = ""               # imitate.py 存的 actor，空字串 = 從零開始
    hind: bool = False           # critic 多看真正的未來（只在訓練時；actor 看不到）
    prior: str = ""              # greedy 的 npz：actor = greedy 分數 + 學出來的修正
    beta: float = 3.
    bonus: float = 6.
    seed: int = 0
    eval_every: int = 10


def gae(r, v, dt, half_life, lam, v_end):
    """v_end：切斷當下的 V。"""
    g, adv, last = .5 ** (dt / half_life), np.zeros(len(r)), 0.
    for k in reversed(range(len(r))):
        nxt = v[k + 1] if k + 1 < len(r) else v_end
        last = r[k] + g[k] * nxt - v[k] + g[k] * lam * last
        adv[k] = last
    return adv, adv + v


def policy(actor, x, g, mask, rng=None, prior=None):
    """rng=None 時取機率最高的動作，否則照機率抽。回傳 (動作, log 機率)。"""
    lp = Q.log_probs(actor, x, g, mask, prior)
    a = lp.argmax(1) if rng is None else np.where(mask, lp - np.log(-np.log(rng.random(lp.shape) * (1 - 2e-12) + 1e-12)), -np.inf).argmax(1)
    return a, lp[np.arange(len(a)), a]


@lru_cache(None)
def base_policy(path):
    from greedy_24h import train as T
    return T.make(*T.load(path))


def rollout(env, episodes, actor, rng=None, keep=False, cfg=Config()):
    """跑完所有回合。keep=True 時多回傳每回合的逐步資料，和切斷當下的觀測。"""
    x, g, m = env.reset(episodes)
    data, last = [[] for _ in episodes], [None] * len(episodes)
    while env.live:
        pr = env.prior(base_policy(cfg.prior), m, cfg.beta, cfg.bonus) if cfg.prior else [None] * len(x)
        a, lp = policy(actor, x, g, m, rng, pr if cfg.prior else None)
        xc, gc = env.hind(cfg.half_life) if keep and cfg.hind else ([None] * len(x),) * 2
        ids, r, dt, cut = env.step(a)
        if keep:
            for j, i in enumerate(ids):
                data[i].append((x[j], g[j], m[j], a[j], lp[j], r[j], dt[j], xc[j], gc[j], pr[j]))
                if cut[j]:
                    xe, ge, _ = env.obs([i])
                    if cfg.hind:
                        xh, gh = env.hind(cfg.half_life, [i])
                        xe, ge = np.concatenate([xe, xh], 2), np.concatenate([ge, gh], 1)
                    last[i] = xe[0], ge[0]
        for i in ids[cut]:
            env.finish(i)
        x, g, m = env.obs()
    return data, last, [env.info(i) for i in range(len(episodes))]


def new_state(cfg):
    F = VecEnv(1, cfg.use_rates).F
    a = N.init(F, NF_GL, NSTOP, cfg.hidden, NQ, cfg.seed * 2 + 1, .01)
    c = N.init(F + 4 * cfg.hind, NF_GL + 6 * cfg.hind, NSTOP, cfg.hidden, 1, cfg.seed * 2 + 2, .3)
    if cfg.prior:
        a["W3"] *= 0; a["b3"] *= 0; a["w4"] *= 0; a["w5"] *= 0; a["b4"] *= 0      # 修正量從 0 開始 = 照 greedy
    if cfg.init:
        with np.load(cfg.init) as z:
            a = {k: z[k] for k in a}
    return dict(actor=a, critic=c, oa=N.Adam(a), oc=N.Adam(c), mu=0., sd=1., update=0, steps=0, best=-1e9, rng=np.random.default_rng([cfg.seed, 11]))


def rescale(s, ret):
    """critic 的輸出是 (V − mu) / sd。換 mu、sd 時同步改輸出層，讓 V 本身不變。"""
    w = 1. if s["update"] == 0 else .1
    mu, sd = (1 - w) * s["mu"] + w * ret.mean(), (1 - w) * s["sd"] + w * (ret.std() + 1e-6)
    c, k = s["critic"], np.float32(s["sd"] / sd)
    for n in ("W3", "b3", "w4", "w5", "b4"):
        c[n] *= k
    c["b4"] += np.float32((s["mu"] - mu) / sd)
    s["mu"], s["sd"] = float(mu), float(sd)


def values(s, x, g):
    return np.concatenate([Q.value(s["critic"], x[i:i + 4096], g[i:i + 4096]) for i in range(0, len(x), 4096)]).astype(float) * s["sd"] + s["mu"]


def update(s, cfg, data, last):
    rng, frac = s["rng"], 1 - s["update"] / cfg.updates
    x, g, m = (np.stack([q[k] for ep in data for q in ep]) for k in range(3))
    a, old = np.array([q[3] for ep in data for q in ep]), np.array([q[4] for ep in data for q in ep], np.float64)
    xc, gc, pr = x, g, None
    if cfg.hind:
        xc, gc = np.concatenate([x, np.stack([q[7] for ep in data for q in ep])], 2), np.concatenate([g, np.stack([q[8] for ep in data for q in ep])], 1)
    if cfg.prior:
        pr = np.stack([q[9] for ep in data for q in ep])
    v, ve = values(s, xc, gc), values(s, np.stack([q[0] for q in last]), np.stack([q[1] for q in last]))
    adv, ret, i = [], [], 0
    for ep, end in zip(data, ve):
        n = len(ep)
        A, R = gae(np.array([q[5] for q in ep]), v[i:i + n], np.array([q[6] for q in ep]), cfg.half_life, cfg.lam, end)
        adv.append(A); ret.append(R); i += n
    adv, ret = np.concatenate(adv), np.concatenate(ret)
    ev = 1 - (ret - v).var() / ret.var()
    adv_sd = float(adv.std())
    rescale(s, ret)
    target, adv = (ret - s["mu"]) / s["sd"], (adv - adv.mean()) / (adv.std() + 1e-8)
    lr, n = cfg.lr * max(.1, frac), len(a)
    st, vl, go = [], [], s["update"] >= cfg.freeze
    for _ in range(cfg.epochs):
        for b in np.array_split(rng.permutation(n), max(1, round(n / cfg.minibatch))):
            if go:
                q, d = Q.actor_grads(s["actor"], x[b], g[b], m[b], a[b], old[b], adv[b], cfg.clip, cfg.ent * frac, None if pr is None else pr[b])
                go = q["kl"] <= 1.5 * cfg.target_kl
                if go:
                    q["actor_norm"] = s["oa"].step(s["actor"], d, (cfg.actor_lr or cfg.lr) * max(.1, frac), cfg.max_norm)
                    st.append(q)
            q, d = Q.critic_grads(s["critic"], xc[b], gc[b], target[b])
            q["critic_norm"] = s["oc"].step(s["critic"], d, lr, cfg.max_norm)
            vl.append(q)
    s["update"] += 1
    s["steps"] += n
    out = {k: float(np.mean([q[k] for q in st])) for k in (st[0] if st else ())}
    return dict(dict.fromkeys(("entropy", "clipfrac"), 0.), **out) | dict(last_kl=float(st[-1]["kl"]) if st else 0., actor_steps=len(st), v_loss=float(np.mean([q["loss"] for q in vl])),
                critic_norm=float(np.mean([q["critic_norm"] for q in vl])), explained_var=float(ev), adv_sd=adv_sd, decisions=n / len(data) / 5)


def saving(info, base):
    c = np.array([q["cost"] for q in info])
    return 100 * (1 - c.sum() / base.sum())


def save(path, s, cfg, **info):
    d = {f"{n}.{k}": v for n in ("actor", "critic") for k, v in s[n].items()}
    d |= {f"{n}.{q}.{k}": v for n in ("oa", "oc") for q in ("m", "v") for k, v in getattr(s[n], q).items()}
    meta = dict(config=asdict(cfg), demand=D.NAME, demand_sha=D.sha(), mu=s["mu"], sd=s["sd"], update=s["update"], steps=s["steps"], best=s["best"],
                ta=s["oa"].t, tc=s["oc"].t, rng=s["rng"].bit_generator.state, **info)
    tmp = Path(str(path) + ".tmp.npz")
    np.savez(tmp, meta=json.dumps(meta), **d)
    os.replace(tmp, path)


def load(path):
    """回傳 (狀態, 設定)。需求模型不同時報錯。"""
    z = np.load(path)
    m = json.loads(str(z["meta"]))
    if (m["demand"], m["demand_sha"]) != (D.NAME, D.sha()):
        raise ValueError(f"{path} 是用別的需求模型訓練的")
    cfg = Config(**m["config"])
    s = new_state(replace(cfg, init=""))     # 參數都在檔案裡，不需要當初的起點檔
    for n in ("actor", "critic"):
        for k in s[n]:
            s[n][k] = z[f"{n}.{k}"]
    for n in ("oa", "oc"):
        for q in ("m", "v"):
            for k in getattr(s[n], q):
                getattr(s[n], q)[k] = z[f"{n}.{q}.{k}"]
    s["oa"].t, s["oc"].t, s["rng"].bit_generator.state = m["ta"], m["tc"], m["rng"]
    s.update({k: m[k] for k in ("mu", "sd", "update", "steps", "best")})
    return s, cfg


def base_costs(episodes, trucks=4):
    """不調度的成本。"""
    env = VecEnv(len(episodes), trucks=trucks)
    env.reset(episodes)
    for i in range(len(episodes)):
        env.finish(i)
    return np.array([env.info(i)["cost"] for i in range(len(episodes))])


def val_episodes(k=2):
    """驗證的兩個上班週，原名單一次、重抽 k 次。"""
    return [D.episode(w, j) for j in [None] + [10_000 + j for j in range(k)] for w in D.VAL]


def train(cfg, out, echo=print, stop_at=None):
    """訓練到 cfg.updates 次更新。out 裡有 last.npz 時自動接著跑。stop_at：先停在第幾次更新（測試接續用）。"""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if (out / "last.npz").exists():
        s, old = load(out / "last.npz")
        if old != cfg:
            raise ValueError(f"{out} 裡的設定和這次不同：{old}")
    else:
        s = new_state(cfg)
    log = [q for q in map(json.loads, open(out / "log.jsonl"))] if (out / "log.jsonl").exists() else []
    log = [q for q in log if q["update"] <= s["update"]]
    (out / "log.jsonl").write_text("".join(json.dumps(q) + "\n" for q in log))
    env, ve = VecEnv(cfg.weeks, cfg.use_rates, cfg.trucks), val_episodes()
    venv, v0, pool = VecEnv(len(ve), cfg.use_rates, cfg.trucks), base_costs(ve, cfg.trucks), D.TRAIN
    if s["update"] == 0:         # 還沒用 PPO 之前的成績
        s["best"] = saving(rollout(venv, ve, s["actor"], cfg=cfg)[2], v0)
        save(out / "best.npz", s, cfg)
        save(out / "start.npz", s, cfg)
        echo(f"u0 VAL {s['best']:.2f}")
    while s["update"] < min(cfg.updates, stop_at or cfg.updates):
        t = time.time()
        eps = [D.episode(pool[i], int(s["rng"].integers(2 ** 40)) + 2 ** 20 if cfg.resample else None) for i in s["rng"].choice(len(pool), cfg.weeks, replace=False)]
        data, last, info = rollout(env, eps, s["actor"], s["rng"], keep=True, cfg=cfg)
        t1 = time.time()
        row = update(s, cfg, data, last)
        row = dict(update=s["update"], steps=s["steps"], train_saving=saving(info, base_costs(eps, cfg.trucks)), **row, s_collect=t1 - t, s_update=time.time() - t1)
        if s["update"] % cfg.eval_every == 0 or s["update"] == cfg.updates:
            row["val_saving"] = saving(rollout(venv, ve, s["actor"], cfg=cfg)[2], v0)
            if row["val_saving"] > s["best"]:
                s["best"] = row["val_saving"]
                save(out / "best.npz", s, cfg)
            save(out / "last.npz", s, cfg)
            echo(f"u{s['update']} {s['steps']:,} train {row['train_saving']:.2f} VAL {row['val_saving']:.2f} best {s['best']:.2f} ent {row['entropy']:.2f} kl {row['last_kl']:.3f} "
                 f"clip {row['clipfrac']:.2f} ev {row['explained_var']:.3f} adv {row['adv_sd']:.1f} vl {row['v_loss']:.3f} dec {row['decisions']:.0f} {row['s_collect']:.1f}+{row['s_update']:.1f}s")
        with open(out / "log.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
    save(out / "last.npz", s, cfg)
    return s
