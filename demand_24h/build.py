"""從組員的逐筆需求建 trips.npz。組員的列一筆不改，只另外加上「從校外騎進來」的人。

倍率 f[s, h] = 1 + STRENGTH * (a[s] - 1) * b[h]
a[s]：讓該站「需求的淨流入」等於真實票證的淨流入，校外來的人要乘多少，夾在 1 到 2 之間。
b[h]：哪些小時缺人。同樣的算法換成 79 站合計、逐小時算，超過 1 的部分除以全天平均。早上 5-8 點不缺，不加。
兩者只用訓練週 3/3-4/25 算。STRENGTH 用 6 個訓練週校準，讓不調度時的每晚車數接近真實。

用法：python3 build.py <raw.npz>。raw.npz 是組員 monthly_csv、midnight.csv 和票證 hourly.csv.gz 的整理檔。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STRENGTH = 0.45
TRAIN = ("2025-03-03", "2025-04-25")


def factors(z, strength):
    dates = z["dates"].tolist()
    train = (pd.to_datetime(dates).weekday.values < 5) & np.array([TRAIN[0] <= x <= TRAIN[1] for x in dates])
    w, o, d = train[z["day"]], z["o"], z["d"]
    h = (z["t"] // 3600).astype(int)
    n = lambda k, x, m: np.bincount(x[w & k], minlength=m)[:m].astype(float)
    parts = lambda x, m: [n(k, y, m) for k, y in ((o == 79, x[0]), ((o != 79) & (d != 79), x[0]), (o != 79, x[1]))]
    net = (z["R"] - z["B"])[train]
    need = lambda p, v: (p[2] + v - p[1]) / np.maximum(p[0], 1)
    a = np.clip(need(parts((d, o), 80), np.r_[net.sum((0, 2)), 0])[:79], 1, 2)
    # 逐小時：校內來的還車 + 騎出去的都在同一小時算，差額是跨區的淨流
    enter, leave = n(o == 79, h, 24), n(d == 79, h, 24)
    b = np.maximum((leave + net.sum((0, 1))) / enter - 1, 0)
    b /= (leave.sum() + net.sum()) / enter.sum() - 1
    return 1 + strength * (a - 1)[:, None] * b


def extra(z, i, f):
    """第 i 天多出來的人：每站每小時照原本的人數補 (f[s, h] - 1) 倍，時間在那個小時內重抽。亂數種子是日期。"""
    m = (z["day"] == i) & (z["o"] == 79)
    rng = np.random.default_rng([2024, i])
    n = np.zeros((79, 24), int)
    np.add.at(n, (z["d"][m], (z["t"][m] // 3600).astype(int)), 1)
    k = np.floor(n * (f - 1) + rng.random(n.shape)).astype(int)
    s, h = np.nonzero(k)
    c = k[s, h]
    s, h = np.repeat(s, c), np.repeat(h, c)
    return np.round((h + rng.random(len(h)) * 0.99997) * 3600, 1), s


def day_rows(z, i, f):
    m = z["day"] == i
    t, s = extra(z, i, f)
    t = np.r_[z["t"][m], t]
    o, d = np.r_[z["o"][m], np.full(len(s), 79)], np.r_[z["d"][m], s]
    a = np.r_[np.zeros(m.sum(), bool), np.ones(len(s), bool)]
    k = np.argsort(t, kind="stable")
    return t[k], o[k], d[k], a[k]


if __name__ == "__main__":
    z = dict(np.load(sys.argv[1]))
    f = factors(z, STRENGTH)
    days = [i for i, x in enumerate(z["dates"]) if pd.Timestamp(str(x)).weekday() < 5]
    rows = [day_rows(z, i, f) for i in days]
    np.savez_compressed(HERE / "trips.npz", dates=z["dates"][days], start=np.cumsum([0] + [len(r[0]) for r in rows]),
                        ds=np.concatenate([np.round(r[0] * 10) for r in rows]).astype(np.int32),
                        o=np.concatenate([r[1] for r in rows]).astype(np.int8), d=np.concatenate([r[2] for r in rows]).astype(np.int8),
                        added=np.concatenate([r[3] for r in rows]), bikes0=z["bikes0"][days].astype(np.int16), factor=f, sno=z["sno"])
    print("平日", len(days), "列", sum(len(r[0]) for r in rows), "加上", sum(r[3].sum() for r in rows))
