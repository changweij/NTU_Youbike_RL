"""PPO 訓練迴圈：收集經驗 → 計算優勢（GAE）→ clip 更新 → 評估，重複。"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import nn
from .episode import Episode


@dataclass
class PPOConfig:
    total_steps: int = 200_000
    n_steps: int = 2048
    minibatch: int = 256
    epochs: int = 10
    lr: float = 3e-4
    gamma: float = 0.995
    lam: float = 0.95
    clip: float = 0.2
    vf_coef: float = 0.5
    ent_coef: float = 0.01
    max_grad_norm: float = 0.5
    hidden: int = 64
    anneal_lr: bool = True
    seed: int = 0


def sample_action(rng, logits):
    lp = nn.log_softmax(logits[None, :])[0]
    a = int(rng.choice(len(lp), p=np.exp(lp)))
    return a, lp[a]


def greedy_cost(params, episode: Episode):
    """固定選機率最高的動作跑一回合，回傳總成本與動作序列。"""
    obs = episode.reset()
    done = episode.world.done or not episode.alive
    actions = []
    while not done:
        logits, _, _ = nn.forward(params, obs[None, :])
        a = int(np.argmax(logits[0]))
        actions.append(a)
        obs, _, done, _ = episode.step(a)
    return episode.cost, actions


def gae(rewards, values, dones, last_value, gamma, lam):
    """dones[t] = 1 表示第 t 步之後回合結束，那一步不往後 bootstrap。"""
    n = len(rewards)
    adv = np.zeros(n)
    last = 0.0
    for t in reversed(range(n)):
        next_v = last_value if t == n - 1 else values[t + 1]
        nonterminal = 1.0 - dones[t]
        delta = rewards[t] + gamma * next_v * nonterminal - values[t]
        last = delta + gamma * lam * nonterminal * last
        adv[t] = last
    return adv, adv + values


def train(cfg: PPOConfig, episode: Episode | None = None, eval_episode: Episode | None = None, log=None):
    episode = episode or Episode()
    eval_episode = eval_episode or Episode(episode.config_fn, episode.demand_fn, episode.reward_scale)
    rng = np.random.default_rng(cfg.seed)
    params = nn.init_params(episode.obs_dim, episode.n_actions, cfg.hidden, cfg.seed)
    opt = nn.Adam(params, lr=cfg.lr)
    history = []
    n_updates = cfg.total_steps // cfg.n_steps
    obs = episode.reset()
    ep_costs = []
    steps = 0

    for update in range(1, n_updates + 1):
        if cfg.anneal_lr:
            opt.lr = cfg.lr * (1.0 - (update - 1) / n_updates)
        O = np.zeros((cfg.n_steps, episode.obs_dim))
        A = np.zeros(cfg.n_steps, dtype=np.int64)
        LP = np.zeros(cfg.n_steps)
        R = np.zeros(cfg.n_steps)
        D = np.zeros(cfg.n_steps)
        V = np.zeros(cfg.n_steps)
        EL = np.zeros(cfg.n_steps)
        for t in range(cfg.n_steps):
            logits, v, _ = nn.forward(params, obs[None, :])
            a, lp = sample_action(rng, logits[0])
            O[t], A[t], LP[t], V[t] = obs, a, lp, v[0]
            obs, r, done, info = episode.step(a)
            R[t], D[t], EL[t] = r, float(done), info["elapsed_s"]
            if done:
                ep_costs.append(episode.cost)
                obs = episode.reset()
        steps += cfg.n_steps
        _, last_v, _ = nn.forward(params, obs[None, :])
        adv, ret = gae(R, V, D, last_v[0], cfg.gamma, cfg.lam)

        idx = np.arange(cfg.n_steps)
        stats = []
        for _ in range(cfg.epochs):
            rng.shuffle(idx)
            for s in range(0, cfg.n_steps, cfg.minibatch):
                mb = idx[s:s + cfg.minibatch]
                mb_adv = adv[mb]
                mb_adv = (mb_adv - mb_adv.mean()) / (mb_adv.std() + 1e-8)
                _, st, g = nn.ppo_loss_and_grads(params, O[mb], A[mb], LP[mb], mb_adv, ret[mb],
                                                 cfg.clip, cfg.vf_coef, cfg.ent_coef)
                nn.clip_grad_norm(g, cfg.max_grad_norm)
                opt.step(params, g)
                stats.append(st)

        g_cost, _ = greedy_cost(params, eval_episode)
        recent = ep_costs[-20:]
        row = {"update": update, "steps": steps,
               "train_cost_mean": float(np.mean(recent)) if recent else float("nan"),
               "greedy_cost": float(g_cost),
               "mean_elapsed_s": float(EL.mean()),
               **{k: float(np.mean([s[k] for s in stats])) for k in stats[0]}}
        history.append(row)
        if log:
            log(row)
    return params, history
