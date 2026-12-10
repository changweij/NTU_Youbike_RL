"""把各次訓練的結果和基準線放在一起比較。

用法（在 final project/ 底下）：python3 -m rl.evaluate
基準線：不調度、簡單規則（sim/control.py），以及隨機選站 200 次的平均與最好值。
"""
from __future__ import annotations

import json
import random
import statistics
from pathlib import Path

from search import macro as M
from sim import control, small
from sim.world import World

from .episode import Episode


def baselines(n_random=200):
    out = {}
    for name, pol in (("不調度", control.no_dispatch), ("簡單規則", control.simple_rule)):
        out[name] = M.cost(control.run(World(small.config(), small.demand()), pol))
    ep, costs = Episode(), []
    for seed in range(n_random):
        rng = random.Random(seed)
        ep.reset()
        done = False
        while not done:
            _, _, done, _ = ep.step(rng.randrange(ep.n_actions))
        costs.append(ep.cost)
    out[f"隨機選站（{n_random} 次平均）"] = statistics.mean(costs)
    out[f"隨機選站（{n_random} 次最好）"] = min(costs)
    return out


def main():
    print("基準線（成本越低越好）")
    for k, v in baselines().items():
        print(f"  {k}: {v:,.0f}")
    root = Path(__file__).resolve().parent / "runs"
    for run in sorted(p for p in root.glob("*") if p.is_dir()):
        costs = []
        for s in sorted(run.glob("seed*/summary.json")):
            d = json.loads(s.read_text())
            costs.append(d["greedy_cost"])
            print(f"  {run.name}/{s.parent.name}: {d['greedy_cost']:,.0f}  動作 {d['greedy_actions']}")
        if costs:
            print(f"{run.name}：{len(costs)} 個種子，平均 {statistics.mean(costs):,.0f}，"
                  f"最好 {min(costs):,.0f}，最差 {max(costs):,.0f}")


if __name__ == "__main__":
    main()
