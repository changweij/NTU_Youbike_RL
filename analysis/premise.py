"""First look at the cascade premise: after an on-campus station becomes empty,
do stations within 300 m lose bikes faster than they normally would?

資料未驗證，結果暫定。

Usage, from /mnt/user-data/outputs:
    python3 -I analysis/premise.py <data_dir>

Reads stations.csv, hourly.csv.gz and snapshots.csv.gz. Writes nothing; all
results go to stdout. Deterministic (fixed bootstrap seed).

Data shape. Every snapshot series is put on one 5-minute grid:
    B[k, g]  bikes at station k, slot g, linear interpolation between the two
             bracketing snapshots; NaN when they are more than 25 min apart.
    L[k, g]  last observed bikes at or before slot g (carried forward).
    V[k, g]  B is defined.
Every outcome and every condition below is a lookup in these [station, slot]
arrays, so the event, its controls and its far-ring comparison are measured
by the same code.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ON_CAMPUS = ["gongguan_campus", "ntu_nearby", "shuiyuan"]
GRID_START = pd.Timestamp("2024-05-01 00:00:00")
GRID_END = pd.Timestamp("2025-06-23 00:00:00")  # last snapshot is 2025-06-22 23:59
SLOT = 300  # seconds
DAY = 288  # slots per day
WEEK = 7 * DAY
W = 6  # 30 minutes in slots
MAX_BRACKET_GAP = 25 * 60  # interpolate only between snapshots <= 25 min apart
MAX_ONSET_GAP = 20 * 60  # the >0 and the 0 snapshot must be <= 20 min apart
WEEKS = [k for k in range(-6, 7) if k != 0]  # control weeks
NEAR = 300.0
FAR = (600.0, 1500.0)
DIST_BINS = [0, 150, 300, 600, 1000, 1500]
LOW_DAY_RATIO = 0.6
RISE_TRUCK = 5  # one-step rise >= 5 bikes: likely truck drop-off
FALL_BIG = 8  # one-step fall >= 8 bikes: truck pickup or a burst of borrows
BOOT = 1000
SEED = 0
TOD = [("07-10", 7, 10), ("10-16", 10, 16), ("16-20", 16, 20), ("20-24", 20, 24), ("00-07", 0, 7)]
SPARSE = ("2025-04-09", "2025-05-12")


def bucket(x):
    return np.digitize(x, [1, 3, 6, 11, 21])  # 0 means 0 bikes; 1..5 are stock bands


def haversine(lat, lon):
    lat, lon = np.radians(lat), np.radians(lon)
    a = np.sin((lat[:, None] - lat[None, :]) / 2) ** 2 + np.cos(lat[:, None]) * np.cos(lat[None, :]) * np.sin((lon[:, None] - lon[None, :]) / 2) ** 2
    return 2 * 6371000 * np.arcsin(np.sqrt(a))


def shift(a, s, fill):
    """out[:, g] = a[:, g + s], fill outside the grid."""
    out = np.full_like(a, fill)
    n = a.shape[1]
    if s >= 0:
        out[:, : n - s] = a[:, s:]
    else:
        out[:, -s:] = a[:, : n + s]
    return out


def all_valid(V, lo, hi):
    """True at [k, g] when V[k, g+lo .. g+hi] are all True."""
    cs = np.concatenate([np.zeros((V.shape[0], 1), np.int32), np.cumsum(V, axis=1, dtype=np.int32)], axis=1)
    n = V.shape[1]
    g = np.arange(n)
    a, b = g + lo, g + hi + 1
    ok = (a >= 0) & (b <= n)
    out = np.zeros(V.shape, bool)
    out[:, ok] = (cs[:, b[ok]] - cs[:, a[ok]]) == (hi - lo + 1)
    return out


def build_grid(snap, snos, n_slots):
    K = len(snos)
    B = np.full((K, n_slots), np.nan, np.float32)
    L = np.full((K, n_slots), np.nan, np.float32)
    slot_t = np.arange(n_slots, dtype=np.int64) * SLOT
    raw = {}
    for k, sno in enumerate(snos):
        d = snap[snap.sno == sno]
        t = ((d.t - GRID_START).dt.total_seconds()).to_numpy(np.int64)
        v = d.available_bikes.to_numpy(np.float32)
        raw[k] = (t, v)
        if len(t) == 0:
            continue
        i = np.searchsorted(t, slot_t, side="right") - 1
        has = i >= 0
        ic = np.clip(i, 0, len(t) - 1)
        nx = np.clip(ic + 1, 0, len(t) - 1)
        exact = has & (t[ic] == slot_t)
        gap = t[nx] - t[ic]
        ok = exact | (has & (ic + 1 < len(t)) & (gap <= MAX_BRACKET_GAP) & (gap > 0))
        frac = np.where(gap > 0, (slot_t - t[ic]) / np.maximum(gap, 1), 0.0)
        interp = v[ic] + (v[nx] - v[ic]) * frac
        B[k] = np.where(ok, np.where(exact, v[ic], interp), np.nan)
        L[k] = np.where(has, v[ic], np.nan)
    return B, L, raw


def excluded_days(hourly, snos, n_days):
    """Weekends, and weekdays whose on-campus borrows are < 60% of the median of
    the same weekday within +-6 weeks (typhoon closures, national holidays)."""
    h = hourly[hourly.sno.isin(snos)]
    day = pd.to_datetime(h.hour.str[:10])
    tot = h.groupby(day).borrows.sum()
    dates = pd.date_range(GRID_START, periods=n_days, freq="D")
    tot = tot.reindex(dates, fill_value=0).to_numpy(float)
    wd = dates.dayofweek.to_numpy()
    low = np.zeros(n_days, bool)
    for d in range(n_days):
        peers = [d + 7 * k for k in WEEKS if 0 <= d + 7 * k < n_days]
        med = np.median(tot[peers]) if peers else np.nan
        low[d] = tot[d] < LOW_DAY_RATIO * med
    excl = (wd >= 5) | low
    return excl, dates, low & (wd < 5)


def hour_features(B, V, hourly_b, hourly_r, n_slots):
    """Per slot g, values for the clock hour that holds g+30 min:
    hloss  bikes lost by snapshots from the start to the end of that hour
    hnet   borrows minus returns in that hour (tickets, no trucks)
    hresid hloss minus hnet: trucks, maintenance, and measurement error."""
    n_h = n_slots // 12
    hs = np.arange(n_h) * 12
    ok_full = all_valid(V, 0, 12)
    he = np.minimum(hs + 12, n_slots - 1)
    ok = ok_full[:, hs] & (hs + 12 < n_slots)
    loss = np.where(ok, B[:, hs] - B[:, he], np.nan)
    net = hourly_b[:, hs] - hourly_r[:, hs]
    hidx = np.minimum((np.arange(n_slots) + W) // 12, n_h - 1)
    return {
        "h_ok": ok[:, hidx] & ~np.isnan(net[:, hidx]),
        "hloss": loss[:, hidx],
        "hnet": net[:, hidx],
        "hresid": (loss - net)[:, hidx],
        "return": hourly_r[:, hs][:, hidx],
    }


def features(B, L, V, hourly_b):
    f = {}
    v06 = all_valid(V, 0, W)
    f["out_ok"] = v06  # outcome window [g, g+30] fully covered
    f["drop"] = np.where(v06, B - shift(B, W, np.nan), np.nan)  # bikes lost in 30 min
    mins = np.stack([shift(L, s, np.nan) for s in range(1, W + 1)]).min(axis=0)
    f["hit"] = np.where(v06, (mins == 0).astype(np.float32), np.nan)  # reached 0 within 30 min
    f["borrow"] = shift(hourly_b, W, np.nan)  # successful borrows in the clock hour holding g+30 min
    step = L - shift(L, -1, np.nan)
    rises = np.stack([shift(step, s, np.nan) for s in range(1, W + 1)])
    f["rise"] = np.nanmax(np.where(np.isnan(rises), -99, rises), axis=0)
    f["fall"] = -np.nanmin(np.where(np.isnan(rises), 99, rises), axis=0)
    clear = np.ones(L.shape, bool)
    for s in range(-W, W + 1):
        clear &= shift(L, s, 0) > 0
    f["focal_clear"] = clear & all_valid(V, -W, W)  # focal had bikes for [g-30, g+30]
    f["predrain"] = np.where(all_valid(V, -W, 0), shift(B, -W, np.nan) - B, np.nan)
    # Timing check: the same station's loss in the 30 min before and after g.
    f["prepost_ok"] = all_valid(V, -W, W)
    f["pre"] = np.where(f["prepost_ok"], f["predrain"], np.nan)
    f["post"] = np.where(f["prepost_ok"], f["drop"], np.nan)
    return f


def find_events(raw, L, V, excl, n_slots):
    """Empty onset: a >0 snapshot followed within 20 min by a 0 snapshot, on a
    kept weekday, after 30 min in which the station had bikes throughout."""
    pre_ok = all_valid(V, -W, 0)
    had = np.ones(L.shape, bool)
    for s in range(-W, 0):
        had &= shift(L, s, 0) > 0
    rows, counts = [], {"raw_onsets": 0, "weekday": 0, "kept_day": 0, "had_bikes_30min": 0, "covered": 0}
    for k, (t, v) in raw.items():
        if len(t) < 2:
            continue
        on = (v[:-1] > 0) & (v[1:] == 0) & ((t[1:] - t[:-1]) <= MAX_ONSET_GAP)
        t0 = t[1:][on]
        counts["raw_onsets"] += len(t0)
        counts["max_raw_onsets_one_station"] = max(counts.get("max_raw_onsets_one_station", 0), len(t0))
        g0 = -(-t0 // SLOT)
        g0 = g0[g0 < n_slots - W - 1]
        day = g0 // DAY
        wd = (GRID_START.dayofweek + day) % 7 < 5
        counts["weekday"] += int(wd.sum())
        g0 = g0[~excl[day]]
        counts["kept_day"] += len(g0)
        g0 = g0[had[k, g0]]
        counts["had_bikes_30min"] += len(g0)
        g0 = g0[pre_ok[k, g0]]
        counts["covered"] += len(g0)
        rows.append(pd.DataFrame({"focal": k, "g0": g0}))
    ev = pd.concat(rows, ignore_index=True).drop_duplicates().sort_values(["g0", "focal"]).reset_index(drop=True)
    return ev, counts


def control_means(pairs, f, L, excl, n_slots, offsets, extra=None, names=("drop", "hit", "borrow"), valid="out_ok"):
    """Mean outcome over the control windows of each (event, station) pair.
    offsets: slot offsets from g0. extra(focal, g, g0) adds a condition.
    A control window needs: a kept weekday, the focal with bikes for
    [g-30, g+30], the station covered by snapshots, and the station's stock in
    the same band as at the event."""
    i, j, g0 = pairs.focal.to_numpy(), pairs.j.to_numpy(), pairs.g0.to_numpy()
    b0 = bucket(L[j, g0])
    out = {}
    sums = {(n, m): np.zeros(len(pairs)) for n in names for m in ["all", "s1", "s2"]}
    cnts = {m: np.zeros(len(pairs)) for m in ["all", "s1", "s2"]}
    for off in offsets:
        g = g0 + off
        inr = (g >= 0) & (g < n_slots)
        gc = np.clip(g, 0, n_slots - 1)
        ok = inr & ~excl[gc // DAY] & f["focal_clear"][i, gc] & f[valid][j, gc]
        ok &= (L[j, gc] >= 1) & (bucket(L[j, gc]) == b0)
        if extra is not None:
            ok &= extra(i, gc, g0)
        s1 = ok & (f["rise"][j, gc] < RISE_TRUCK)
        s2 = s1 & (f["fall"][j, gc] < FALL_BIG)
        for m, mask in [("all", ok), ("s1", s1), ("s2", s2)]:
            cnts[m] += mask
            for n in names:
                sums[(n, m)] += np.where(mask, np.nan_to_num(f[n][j, gc]), 0)
    for m in ["all", "s1", "s2"]:
        out[f"n_ctrl_{m}"] = cnts[m]
        for n in names:
            out[f"{n}_ctrl_{m}"] = np.where(cnts[m] > 0, sums[(n, m)] / np.maximum(cnts[m], 1), np.nan)
    return pd.DataFrame(out, index=pairs.index)


def boot(diff, cluster, stat, rng):
    """Cluster bootstrap over days: 95% CI of the mean or the median."""
    diff = np.asarray(diff, float)
    codes, cl = np.unique(np.asarray(cluster), return_inverse=True)
    nc = len(codes)
    if stat == "mean":
        s = np.bincount(cl, weights=diff, minlength=nc)
        c = np.bincount(cl, minlength=nc).astype(float)
        reps = []
        for _ in range(BOOT):
            w = rng.multinomial(nc, np.full(nc, 1 / nc))
            reps.append((w * s).sum() / (w * c).sum())
        point = diff.mean()
    else:
        order = np.argsort(diff, kind="mergesort")
        ds, cs = diff[order], cl[order]
        reps = []
        for _ in range(BOOT):
            w = rng.multinomial(nc, np.full(nc, 1 / nc))[cs]
            cw = np.cumsum(w)
            reps.append(ds[np.searchsorted(cw, cw[-1] / 2)])
        point = np.median(diff)
    lo, hi = np.percentile(reps, [2.5, 97.5])
    return point, lo, hi


def summarize(label, df, ycol, ccol, rng, stats=("mean", "median")):
    d = df.dropna(subset=[ycol, ccol])
    diff = d[ycol] - d[ccol]
    parts = [f"{label}: pairs {len(d):,}, events {d.ev.nunique():,}, days {d.day.nunique()}",
             f"event mean {d[ycol].mean():.3f}, control mean {d[ccol].mean():.3f}"]
    for st in stats:
        p, lo, hi = boot(diff.to_numpy(), d.day.to_numpy(), st, rng)
        parts.append(f"{st} diff {p:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    print("  " + " | ".join(parts))


def main():
    data_dir = Path(sys.argv[1])
    rng = np.random.default_rng(SEED)
    st = pd.read_csv(data_dir / "stations.csv", encoding="utf-8-sig", dtype={"sno": "str"})
    st = st[st.scope.isin(ON_CAMPUS)].sort_values("sno").reset_index(drop=True)
    snos = st.sno.tolist()
    K = len(snos)
    dist = haversine(st.latitude.to_numpy(), st.longitude.to_numpy())
    np.fill_diagonal(dist, np.inf)

    snap = pd.read_csv(data_dir / "snapshots.csv.gz", encoding="utf-8-sig", dtype={"sno": "str"})
    snap = snap[snap.sno.isin(snos)].copy()
    snap["t"] = pd.to_datetime(snap.snapshot_at)
    snap = snap.sort_values(["sno", "t"], kind="mergesort")
    hourly = pd.read_csv(data_dir / "hourly.csv.gz", encoding="utf-8-sig", dtype={"sno": "str"}, usecols=["sno", "hour", "borrows", "returns"])

    n_slots = int((GRID_END - GRID_START).total_seconds() // SLOT)
    n_days = n_slots // DAY
    B, L, raw = build_grid(snap, snos, n_slots)
    V = ~np.isnan(B)
    excl, dates, low_days = excluded_days(hourly, snos, n_days)

    hours = pd.date_range(GRID_START, periods=n_slots // 12, freq="h").strftime("%Y-%m-%d %H:%M:%S")

    def per_slot(col):
        a = hourly.pivot(index="sno", columns="hour", values=col).reindex(index=snos, columns=hours).to_numpy(np.float32)
        return np.repeat(a, 12, axis=1)[:, :n_slots]

    hourly_b, hourly_r = per_slot("borrows"), per_slot("returns")

    f = features(B, L, V, hourly_b)
    f.update(hour_features(B, V, hourly_b, hourly_r, n_slots))
    ev, counts = find_events(raw, L, V, excl, n_slots)
    ev["ev"] = np.arange(len(ev))
    ev["day"] = ev.g0 // DAY
    ev["hour"] = (ev.g0 % DAY) // 12
    ev["P"] = f["predrain"][ev.focal, ev.g0]
    ev["still_empty_15"] = L[ev.focal, ev.g0 + 3] == 0

    print("# 新意前提初步檢驗（資料未驗證，結果暫定）")
    print(f"on-campus stations: {K}; neighbors within {NEAR:.0f} m per station: mean {np.mean((dist <= NEAR).sum(1)):.1f}; "
          f"nearest-neighbor distance median {np.median(dist.min(1)):.0f} m")
    gaps = np.concatenate([np.diff(t) for t, _ in raw.values() if len(t) > 1]) / 60
    print(f"snapshot gap minutes, quantiles 50/90/99: {np.percentile(gaps, [50, 90, 99]).round(1).tolist()}")
    print(f"grid slots: {n_slots:,}; slots with interpolated bikes: {V.mean():.1%}")
    print(f"excluded low-activity weekdays: {int(low_days.sum())}: {', '.join(dates[low_days].strftime('%Y-%m-%d'))}")
    print(f"onset filter counts: {counts}")
    print(f"events kept: {len(ev):,} on {ev.day.nunique()} days")

    # (event, station) pairs for every on-campus station within 1500 m of the focal.
    jj = [np.where(dist[i] <= FAR[1])[0] for i in range(K)]
    pairs = ev.loc[ev.index.repeat([len(jj[i]) for i in ev.focal])].copy()
    pairs["j"] = np.concatenate([jj[i] for i in ev.focal])
    pairs["dist"] = dist[pairs.focal, pairs.j]
    pairs = pairs.reset_index(drop=True)
    n_all = len(pairs)
    has_bikes = L[pairs.j, pairs.g0] >= 1
    covered = f["out_ok"][pairs.j, pairs.g0]
    near0 = pairs.dist <= NEAR
    pairs = pairs[has_bikes & covered].reset_index(drop=True)
    print(f"pairs within 1500 m: {n_all:,}; dropped because station had 0 bikes at onset: {int((~has_bikes).sum()):,}; "
          f"dropped for thin snapshot coverage in [t0, t0+30]: {int((has_bikes & ~covered).sum()):,} "
          f"(within {NEAR:.0f} m: {int((has_bikes & ~covered & near0).sum()):,})")
    for n in ["drop", "hit", "borrow"]:
        pairs[n] = f[n][pairs.j, pairs.g0]
    pairs["rise"] = f["rise"][pairs.j, pairs.g0]
    pairs["fall"] = f["fall"][pairs.j, pairs.g0]

    # Design A: same station, same weekday and clock slot, +-6 weeks, focal had bikes.
    ca = control_means(pairs, f, L, excl, n_slots, [k * WEEK for k in WEEKS])
    A = pairs.join(ca)
    thin = A.n_ctrl_all < 2
    print(f"design A: pairs with < 2 control weeks dropped: {int(thin.sum()):,} of {len(A):,}")
    A = A[~thin]
    sparse = (dates[A.day] >= SPARSE[0]) & (dates[A.day] < SPARSE[1])
    print(f"design A pairs inside the sparse period {SPARSE[0]}..{SPARSE[1]}: {int(sparse.sum()):,}")

    print("\n## A. 同站、同星期、同時刻、前後 6 週對照（焦點站當時有車）")
    near = A[A.dist <= NEAR]
    far = A[(A.dist >= FAR[0]) & (A.dist <= FAR[1])]
    for n, lab in [("drop", "30 分鐘內少掉的車數"), ("hit", "30 分鐘內見底的比例"), ("borrow", "該小時成功借車數 (trips)")]:
        print(f"[{lab}]")
        summarize(f"near <= {NEAR:.0f} m", near, n, f"{n}_ctrl_all", rng)
        summarize(f"far {FAR[0]:.0f}-{FAR[1]:.0f} m", far, n, f"{n}_ctrl_all", rng)

    print("\n## A 依距離分段（平均差）")
    for n, lab in [("drop", "少掉的車數"), ("borrow", "借車數 (trips)")]:
        print(f"[{lab}]")
        for lo, hi in zip(DIST_BINS[:-1], DIST_BINS[1:]):
            summarize(f"{lo}-{hi} m", A[(A.dist > lo) & (A.dist <= hi)], n, f"{n}_ctrl_all", rng, stats=("mean",))

    print("\n## B. 區域忙碌控制：近站超額 減 遠站超額（每個事件一筆）")
    for n in ["drop", "hit", "borrow"]:
        A[f"x_{n}"] = A[n] - A[f"{n}_ctrl_all"]
    for n, lab in [("drop", "少掉的車數"), ("hit", "見底比例"), ("borrow", "借車數 (trips)")]:
        xn = near.assign(x=near[n] - near[f"{n}_ctrl_all"]).dropna(subset=["x"]).groupby("ev").x.mean()
        xf = far.assign(x=far[n] - far[f"{n}_ctrl_all"]).dropna(subset=["x"]).groupby("ev").x.mean()
        did = (xn - xf).dropna()
        dd = ev.set_index("ev").loc[did.index, "day"].to_numpy()
        p, lo, hi = boot(did.to_numpy(), dd, "mean", rng)
        pm, lom, him = boot(did.to_numpy(), dd, "median", rng)
        print(f"  [{lab}] events {len(did):,}, days {len(np.unique(dd))} | near excess {xn.loc[did.index].mean():+.3f}, far excess {xf.loc[did.index].mean():+.3f} | "
              f"mean DiD {p:+.3f} [{lo:+.3f}, {hi:+.3f}] | median DiD {pm:+.3f} [{lom:+.3f}, {him:+.3f}]")

    print("\n## B 依時段（少掉的車數，DiD 平均）")
    xn = near.assign(x=near["drop"] - near.drop_ctrl_all).groupby("ev").x.mean()
    xf = far.assign(x=far["drop"] - far.drop_ctrl_all).groupby("ev").x.mean()
    did = (xn - xf).dropna()
    evi = ev.set_index("ev").loc[did.index]
    for lab, h0, h1 in TOD:
        m = ((evi.hour >= h0) & (evi.hour < h1)).to_numpy()
        if m.sum() < 30:
            continue
        p, lo, hi = boot(did.to_numpy()[m], evi.day.to_numpy()[m], "mean", rng)
        mn = near.hour.between(h0, h1 - 1)
        pn, lon, hin = boot((near["drop"] - near.drop_ctrl_all)[mn].to_numpy(), near.day[mn].to_numpy(), "mean", rng)
        print(f"  {lab}: events {int(m.sum()):,} | near excess {pn:+.3f} [{lon:+.3f}, {hin:+.3f}] | DiD {p:+.3f} [{lo:+.3f}, {hi:+.3f}]")

    print("\n## C. 焦點站差點見底對照（前 30 分鐘流失 >= 事件、但當時與之後 30 分鐘都有車；+-6 週、+-30 分鐘）")
    nearp = pairs[pairs.dist <= NEAR].copy()
    P = ev.set_index("ev").P
    pe = P.loc[nearp.ev].to_numpy()

    def drained_as_much(i, g, g0):
        return f["predrain"][i, g] >= pe

    offs = [k * WEEK + s for k in WEEKS for s in range(-W, W + 1)]
    cc = control_means(nearp, f, L, excl, n_slots, offs, extra=drained_as_much)
    C = nearp.join(cc)
    thinc = C.n_ctrl_all < 2
    print(f"  pairs within {NEAR:.0f} m: {len(C):,}; dropped for < 2 near-miss windows: {int(thinc.sum()):,}")
    C = C[~thinc]
    for n, lab in [("drop", "少掉的車數"), ("hit", "見底比例"), ("borrow", "借車數 (trips)")]:
        summarize(f"[{lab}] near", C, n, f"{n}_ctrl_all", rng)
    print("  依時段（少掉的車數）")
    for lab, h0, h1 in TOD:
        m = C.hour.between(h0, h1 - 1)
        if m.sum() < 30:
            continue
        summarize(f"  {lab}", C[m], "drop", "drop_ctrl_all", rng, stats=("mean",))

    print("\n## D. 調度車敏感度（A 設計、300 m 內、少掉的車數）")
    s1 = near[near.rise < RISE_TRUCK]
    s2 = s1[s1.fall < FALL_BIG]
    summarize("all windows", near, "drop", "drop_ctrl_all", rng, stats=("mean",))
    summarize(f"drop windows with a one-step rise >= {RISE_TRUCK}", s1[s1.n_ctrl_s1 >= 2], "drop", "drop_ctrl_s1", rng, stats=("mean",))
    summarize(f"also drop one-step fall >= {FALL_BIG}", s2[s2.n_ctrl_s2 >= 2], "drop", "drop_ctrl_s2", rng, stats=("mean",))
    s1c = C[C.rise < RISE_TRUCK]
    summarize(f"design C, drop rise >= {RISE_TRUCK}", s1c[s1c.n_ctrl_s1 >= 2], "drop", "drop_ctrl_s1", rng, stats=("mean",))
    near_pairs = pairs[pairs.dist <= NEAR]
    c3 = control_means(near_pairs, f, L, excl, n_slots, [k * WEEK for k in WEEKS if abs(k) <= 3], names=("drop",))
    A3 = near_pairs.join(c3)
    summarize("design A with +-3 weeks only", A3[A3.n_ctrl_all >= 2], "drop", "drop_ctrl_all", rng, stats=("mean",))

    print("\n## F. 時間先後：焦點站見底前 30 分鐘 vs 見底後 30 分鐘的超額流失（A 對照，前後都有覆蓋的配對）")
    pp = pairs[f["prepost_ok"][pairs.j, pairs.g0]].copy()
    pp["pre"] = f["pre"][pp.j, pp.g0]
    pp["post"] = f["post"][pp.j, pp.g0]
    cp = control_means(pp, f, L, excl, n_slots, [k * WEEK for k in WEEKS], names=("pre", "post"), valid="prepost_ok")
    pp = pp.join(cp)
    pp = pp[pp.n_ctrl_all >= 2]
    pp["x_pre"] = pp.pre - pp.pre_ctrl_all
    pp["x_post"] = pp.post - pp.post_ctrl_all
    for lab, m in [(f"near <= {NEAR:.0f} m", pp.dist <= NEAR), (f"far {FAR[0]:.0f}-{FAR[1]:.0f} m", (pp.dist >= FAR[0]) & (pp.dist <= FAR[1]))]:
        d = pp[m]
        summarize(f"{lab} pre-onset excess", d, "pre", "pre_ctrl_all", rng, stats=("mean",))
        summarize(f"{lab} post-onset excess", d, "post", "post_ctrl_all", rng, stats=("mean",))
        p, lo, hi = boot((d.x_post - d.x_pre).to_numpy(), d.day.to_numpy(), "mean", rng)
        print(f"  {lab} post minus pre excess: {p:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    xn = pp[pp.dist <= NEAR].assign(x=lambda d: d.x_post - d.x_pre).groupby("ev").x.mean()
    xf = pp[(pp.dist >= FAR[0]) & (pp.dist <= FAR[1])].assign(x=lambda d: d.x_post - d.x_pre).groupby("ev").x.mean()
    did = (xn - xf).dropna()
    p, lo, hi = boot(did.to_numpy(), ev.set_index("ev").loc[did.index, "day"].to_numpy(), "mean", rng)
    print(f"  near minus far of (post minus pre): events {len(did):,}, {p:+.3f} [{lo:+.3f}, {hi:+.3f}]")

    print("\n## G. 量級檢查：近站多出的借車，能否全由焦點站失去的借車解釋")
    i, g0 = ev.focal.to_numpy(), ev.g0.to_numpy()
    own = f["borrow"][i, g0]
    s, c = np.zeros(len(ev)), np.zeros(len(ev))
    for k in WEEKS:
        g = g0 + k * WEEK
        gc = np.clip(g, 0, n_slots - 1)
        ok = (g >= 0) & (g < n_slots) & ~excl[gc // DAY] & f["focal_clear"][i, gc]
        s += np.where(ok, np.nan_to_num(f["borrow"][i, gc]), 0)
        c += ok
    usual = np.where(c >= 2, s / np.maximum(c, 1), np.nan)
    m = ~np.isnan(usual) & ~np.isnan(own)
    lost = usual[m] - own[m]
    n_near = np.array([((dist[a] <= NEAR) & (L[:, b] >= 1)).sum() for a, b in zip(i, g0)])
    print(f"  focal borrows in the clock hour holding t0+30: usual {usual[m].mean():.2f}, on event day {own[m].mean():.2f}, lost {lost.mean():+.2f} (events {int(m.sum()):,})")
    print(f"  near stations with bikes at onset per event: mean {n_near.mean():.1f}")
    co = 0
    for _, grp in ev.groupby("day"):
        a, b = grp.focal.to_numpy(), grp.g0.to_numpy()
        close = (dist[a][:, a] <= NEAR) & (np.abs(b[:, None] - b[None, :]) <= 3)
        co += int(close.any(axis=1).sum())
    print(f"  events with another kept onset within {NEAR:.0f} m and 15 min: {co:,} of {len(ev):,} ({co / len(ev):.0%})")
    nb = near.dropna(subset=["borrow", "borrow_ctrl_all"])
    fb = far.dropna(subset=["borrow", "borrow_ctrl_all"])
    per_near = (nb.borrow - nb.borrow_ctrl_all).mean() - (fb.borrow - fb.borrow_ctrl_all).mean()
    print(f"  near-specific extra borrows per station-hour (near minus far excess): {per_near:+.2f}; times stations: {per_near * n_near.mean():+.2f} per hour")
    nd = near.dropna(subset=["drop", "drop_ctrl_all"])
    fd = far.dropna(subset=["drop", "drop_ctrl_all"])
    per_near_d = (nd["drop"] - nd.drop_ctrl_all).mean() - (fd["drop"] - fd.drop_ctrl_all).mean()
    print(f"  near-specific extra bike loss per station per 30 min: {per_near_d:+.2f}; times stations: {per_near_d * n_near.mean():+.2f} per 30 min")

    print("\n## H. 分解：同一整點小時的快照淨流失 = 票證淨借出 (借-還) + 殘差（調度車等）；A 對照")
    hp = pairs[f["h_ok"][pairs.j, pairs.g0]].copy()
    hn = ("hloss", "hnet", "hresid", "borrow", "return")
    for n in hn:
        hp[n] = f[n][hp.j, hp.g0]
    hp = hp.join(control_means(hp, f, L, excl, n_slots, [k * WEEK for k in WEEKS], names=hn, valid="h_ok"))
    hp = hp[hp.n_ctrl_all >= 2]
    for n, lab in [("hloss", "快照淨流失"), ("hnet", "票證淨借出"), ("hresid", "殘差"), ("borrow", "借車"), ("return", "還車")]:
        xn = hp[hp.dist <= NEAR].assign(x=lambda d: d[n] - d[f"{n}_ctrl_all"])
        xf = hp[(hp.dist >= FAR[0]) & (hp.dist <= FAR[1])].assign(x=lambda d: d[n] - d[f"{n}_ctrl_all"])
        pn, lon, hin = boot(xn.x.to_numpy(), xn.day.to_numpy(), "mean", rng)
        pf, lof, hif = boot(xf.x.to_numpy(), xf.day.to_numpy(), "mean", rng)
        did = (xn.groupby("ev").x.mean() - xf.groupby("ev").x.mean()).dropna()
        pd_, lod, hid = boot(did.to_numpy(), ev.set_index("ev").loc[did.index, "day"].to_numpy(), "mean", rng)
        print(f"  [{lab}] near excess {pn:+.3f} [{lon:+.3f}, {hin:+.3f}] (pairs {len(xn):,}) | far excess {pf:+.3f} [{lof:+.3f}, {hif:+.3f}] | DiD {pd_:+.3f} [{lod:+.3f}, {hid:+.3f}] (events {len(did):,})")

    print("\n## E. 探索：焦點站 15 分鐘後是否仍空（屬事後變數，只供參考）")
    for flag, lab in [(True, "15 分鐘後仍空"), (False, "15 分鐘內已有車")]:
        m = near.ev.map(ev.set_index("ev").still_empty_15) == flag
        summarize(f"A near, {lab}", near[m], "drop", "drop_ctrl_all", rng, stats=("mean",))
        mc = C.ev.map(ev.set_index("ev").still_empty_15) == flag
        summarize(f"C near, {lab}", C[mc], "drop", "drop_ctrl_all", rng, stats=("mean",))


if __name__ == "__main__":
    main()
