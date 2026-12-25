"""訓練。python3 -m rl.v5.train <輸出資料夾> [--updates 400 --weeks 3 --half-life 21600 --seed 0 ...]

旗標照 ppo.Config 自動產生。資料夾裡有 last.npz 時會接著跑。輸出：best.npz（驗證最好的一次）、last.npz、log.jsonl。
"""
import argparse
from dataclasses import fields

from .ppo import Config, train

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    for f in fields(Config):
        name = "--" + f.name.replace("_", "-")
        if isinstance(f.default, bool):
            ap.add_argument(name, action=argparse.BooleanOptionalAction, default=f.default)
        else:
            ap.add_argument(name, type=type(f.default), default=f.default)
    a = vars(ap.parse_args())
    out = a.pop("out")
    train(Config(**a), out, echo=lambda m: print(m, flush=True))
