"""24 小時需求。一個回合 = 一個上班週，週一 00:00 到週五 24:00 連續。greedy、OR、PPO 都從這裡拿學生。

week(monday, seed)：以 trips.npz 那五天的名單為平均，重新抽一批學生。
    每站每小時先抽一個起伏倍率 g（平均 1、標準差 CV），名單上的每個人再出現 Poisson(g) 次，時刻在小時內重抽。
    CV 用訓練週校準，讓「同月平日之間的變異數 / 平均」接近真實票證。
seed=None：原名單，不重抽。
"""
from __future__ import annotations

import datetime as dt
import hashlib
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
NAME, NS, DAYS, DAY, CV = "24h", 79, 5, 86400.0, .28
TRAIN = tuple(str(dt.date(2025, 3, 3) + dt.timedelta(7 * k)) for k in range(8))   # 3/3 到 4/25
VAL = ("2025-04-28", "2025-05-05")
TEST = ("2025-05-12", "2025-05-19")


@lru_cache(None)
def table():
    with np.load(HERE / "trips.npz") as z:
        return dict(z)


@lru_cache(None)
def sha():
    return hashlib.sha256((HERE / "trips.npz").read_bytes()).hexdigest()[:16]


def index(day):
    return table()["dates"].tolist().index(day)


def rows(i, seed, cv=CV):
    """第 i 個平日：(秒, 起點, 終點)，79 是校外，照時間排。"""
    z = table()
    a, b = z["start"][i], z["start"][i + 1]
    t, o, d = z["ds"][a:b] / 10, z["o"][a:b].astype(int), z["d"][a:b].astype(int)
    if seed is None:
        return t, o, d
    r = np.random.default_rng([seed, i, 24])
    g = r.gamma(1 / cv ** 2, cv ** 2, (2, NS, 24)) if cv else np.ones((2, NS, 24))
    h, out = (t // 3600).astype(int), o == NS                     # 校內出發看起點，校外進來看終點
    n = r.poisson(g[out.astype(int), np.where(out, d, o), h])
    h, o, d = np.repeat(h, n), np.repeat(o, n), np.repeat(d, n)
    t = (h + r.random(len(h))) * 3600
    k = np.argsort(t, kind="stable")
    return t[k], o[k], d[k]


def week(monday, seed, cv=CV):
    """回傳 (秒, 起點, 終點, 週一零點各站車數)。秒從週一 00:00 連續累計到 432,000。"""
    i = index(monday)
    x = [rows(i + k, seed, cv) for k in range(DAYS)]
    return (np.concatenate([q[0] + k * DAY for k, q in enumerate(x)]), np.concatenate([q[1] for q in x]),
            np.concatenate([q[2] for q in x]), table()["bikes0"][i].astype(np.int32))
