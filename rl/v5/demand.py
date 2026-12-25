"""需求來源。PPO 只透過這裡拿需求，內容來自 demand_24h（和 greedy_24h 同一份）。

一個回合是一週：週一 00:00 到週五 24:00，連續 5 天。Episode(students, bikes0, t0, t1, wd0)。
seed=None 是固定名單，給數字就重新抽一批學生。
"""
from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

import numpy as np

from demand_24h import generate as G
from greedy_24h import fast as W

NAME, sha, TRAIN, VAL, TEST, DAY = G.NAME, G.sha, G.TRAIN, G.VAL, G.TEST, G.DAY


class Episode(NamedTuple):
    students: np.ndarray
    bikes0: np.ndarray
    t0: float
    t1: float
    wd0: int


def episode(monday, seed, days=5):
    s, b0 = W.encode(monday, seed)
    return Episode(s[s["t"] < days * DAY], b0, 0.0, days * DAY, 0)


@lru_cache(None)
def rates():
    """訓練週的平均每小時想借、想還人次，(2, 79, 120)，週一 00:00 起。還車時刻 = 出現時刻 + 騎車時間。"""
    out, D = np.zeros((2, 80, 120)), np.ctypeslib.as_array(W.cworld().D)
    for w in TRAIN:
        s = W.encode(w, None)[0]
        o, d, h = s["o"].astype(int), s["d"].astype(int), lambda t: (t // 3600).astype(int) % 120
        np.add.at(out[0], (np.minimum(o, 79), h(s["t"])), 1)
        np.add.at(out[1], (np.minimum(d, 79), h(s["t"] + D[o, d] / 4)), 1)
    return np.ascontiguousarray(out[:, :79] / len(TRAIN))
