"""在小環境上訓練 PPO。

用法（在 final project/ 底下）：
    python3 -m rl.train --name default --seeds 0 1 2 3 4 --steps 409600
    python3 -m rl.train --name ent003 --seeds 0 1 2 --steps 409600 --ent 0.03 --no-anneal

每個種子輸出到 rl/runs/<name>/seed<k>/：metrics.csv（每次更新一列）、params.npz、summary.json。
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .episode import Episode
from .ppo import PPOConfig, greedy_cost, train


def run_seed(cfg: PPOConfig, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    t0 = time.time()
    params, history = train(cfg, Episode(), log=rows.append)
    with open(out / "metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0]))
        w.writeheader()
        w.writerows(history)
    np.savez(out / "params.npz", **params)
    cost, actions = greedy_cost(params, Episode())
    summary = {"config": asdict(cfg), "greedy_cost": cost, "greedy_actions": actions,
               "best_greedy_cost_during_training": min(h["greedy_cost"] for h in history),
               "seconds": round(time.time() - t0, 1)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--steps", type=int, default=409_600)
    ap.add_argument("--ent", type=float, default=0.01)
    ap.add_argument("--no-anneal", action="store_true")
    args = ap.parse_args()
    root = Path(__file__).resolve().parent / "runs" / args.name
    for seed in args.seeds:
        cfg = PPOConfig(total_steps=args.steps, seed=seed, ent_coef=args.ent, anneal_lr=not args.no_anneal)
        s = run_seed(cfg, root / f"seed{seed}")
        print(f"{args.name} seed {seed}: greedy cost {s['greedy_cost']:.0f} "
              f"(best during training {s['best_greedy_cost_during_training']:.0f}), {s['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
