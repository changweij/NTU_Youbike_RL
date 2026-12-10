"""Check the README claims of the NTU YouBike dataset against its own files.

Usage, from /mnt/user-data/outputs:
    python3 -I analysis/consistency.py <data_dir>

<data_dir> is the folder that holds stations.csv, station_months.csv,
hourly.csv.gz, snapshots.csv.gz and trips.csv.gz. The script only reads.
Output goes to stdout. It is deterministic.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

FMT = "%Y-%m-%d %H:%M:%S"
ON_CAMPUS = {"gongguan_campus", "ntu_nearby", "shuiyuan"}

rows = []  # (claim, readme value, data value, verdict)


def claim(name, readme, data, ok):
    verdict = "一致" if ok else "不一致"
    rows.append((name, str(readme), str(data), verdict))


def unchecked(name, readme, why):
    rows.append((name, str(readme), why, "無法檢查"))


def read(data_dir, name, **kw):
    return pd.read_csv(data_dir / name, encoding="utf-8-sig", **kw)


def load(data_dir):
    st = read(data_dir, "stations.csv", dtype={"sno": "str"})
    sm = read(data_dir, "station_months.csv", dtype={"sno": "str"})
    h = read(data_dir, "hourly.csv.gz", dtype={"sno": "str"})
    s = read(data_dir, "snapshots.csv.gz", dtype={"sno": "str"})
    tr = read(
        data_dir,
        "trips.csv.gz",
        dtype={
            "borrow_sno": "str",
            "return_sno": "str",
            "borrow_station_name": "str",
            "return_station_name": "str",
            "vehicle_type": "str",
        },
    )
    for c in ["borrow_station_name", "return_station_name", "vehicle_type", "borrow_sno", "return_sno"]:
        tr[c] = tr[c].astype("category")  # few distinct values; saves about 0.8 GB
    return st, sm, h, s, tr


def check_row_counts(st, sm, h, s, tr):
    for name, df, n in [
        ("stations.csv", st, 79),
        ("station_months.csv", sm, 1082),
        ("hourly.csv.gz", h, 790032),
        ("snapshots.csv.gz", s, 2222372),
        ("trips.csv.gz", tr, 8732165),
    ]:
        claim(f"列數 {name}", f"{n:,}", f"{len(df):,}", len(df) == n)


def check_station_months(st, sm):
    per_month = sm.groupby("month").sno.nunique()
    expect = {m: 73 for m in ["2024-05", "2024-06", "2024-07"]}
    expect.update({m: 78 for m in ["2024-08", "2024-09", "2024-10", "2024-11", "2024-12", "2025-01"]})
    expect.update({m: 79 for m in ["2025-02", "2025-03", "2025-04", "2025-05", "2025-06"]})
    got = per_month.to_dict()
    claim(
        "各月站數 73 / 78 / 79",
        "2024-05..07=73, 2024-08..2025-01=78, 2025-02起=79",
        ", ".join(f"{m}={got.get(m)}" for m in sorted(set(got) | set(expect))),
        got == expect,
    )
    new_feb = set(sm[sm.month == "2025-02"].sno) - set(sm[sm.month == "2025-01"].sno)
    names = st.set_index("sno").loc[sorted(new_feb), "station_name"].tolist()
    claim("2025-02 新增站為臺大人文館", "臺大人文館", ", ".join(names), any("人文館" in n for n in names))
    claim("stations.csv 站數", 79, st.sno.nunique(), st.sno.nunique() == 79)
    print("stations by scope:", st.scope.value_counts().to_dict())


def hourly_grid(h, sm):
    """hourly should be exactly one row per (station in that month) x (hour of that month)."""
    dup = h.duplicated(["sno", "hour"]).sum()
    h_month = h.hour.str[:7]
    hm = pd.DataFrame({"sno": h.sno, "month": h_month}).value_counts().rename("n").reset_index()
    hm = hm.merge(sm[["month", "sno"]], on=["month", "sno"], how="outer", indicator=True)
    days = pd.to_datetime(hm.month + "-01").dt.days_in_month
    full = (hm._merge == "both") & (hm.n == days * 24)
    claim(
        "hourly 為「站-月 x 小時」完整格網，主鍵唯一",
        "主鍵 sno, hour",
        f"重複鍵 {dup}；站-月不完整 {int((~full).sum())} 個",
        dup == 0 and full.all(),
    )


def check_totals(st, sm, h, tr):
    b_trip = tr.borrow_sno.notna().sum()
    r_trip = tr.return_sno.notna().sum()
    rh = pd.to_datetime(tr.return_hour, format=FMT)
    r_trip_in = (tr.return_sno.notna() & (rh < "2025-07-01")).sum()
    sources = {
        "hourly": (h.borrows.sum(), h.returns.sum()),
        "station_months": (sm.borrows.sum(), sm.returns.sum()),
        "stations": (st.borrows.sum(), st.returns.sum()),
    }
    for src, (b, r) in sources.items():
        claim(f"成功借車總數 ({src})", "6,535,064", f"{b:,}", b == 6535064)
        claim(f"成功還車總數 ({src})", "6,428,406", f"{r:,}", r == 6428406)
    claim("成功借車總數 (trips 中 borrow_sno 非空)", "6,535,064", f"{b_trip:,}", b_trip == 6535064)
    claim(
        "成功還車總數 (trips 中 return_sno 非空)",
        "6,428,406",
        f"{r_trip:,}；其中 return_hour 在 2025-07 以後 {r_trip - r_trip_in}，扣掉後 {r_trip_in:,}",
        r_trip_in == 6428406,
    )


def check_out_of_scope(st, tr):
    inb = tr.borrow_sno.notna()
    out = inb & tr.return_sno.isna()
    share = out.sum() / inb.sum()
    claim("範圍內借車還到範圍外約 35%", "約 35%", f"{out.sum():,} / {inb.sum():,} = {share:.1%}", round(share, 2) == 0.35)
    # Same share restricted to on-campus scopes, for context.
    oncampus = set(st[st.scope.isin(ON_CAMPUS)].sno)
    inb_c = tr.borrow_sno.isin(oncampus)
    out_c = inb_c & tr.return_sno.isna()
    print(f"out-of-scope return share, on-campus borrow stations only: {out_c.sum() / inb_c.sum():.1%}")


def check_impossible(tr):
    bh = pd.to_datetime(tr.borrow_hour, format=FMT)
    rh = pd.to_datetime(tr.return_hour, format=FMT)
    gap = (rh - bh).dt.total_seconds()
    bad = (gap - tr.ride_duration_seconds).abs() >= 3600
    claim("小時與騎乘秒數無法相容的旅次", 6, int(bad.sum()), bad.sum() == 6)
    print("impossible trips:")
    print(tr.loc[bad, ["borrow_hour", "borrow_sno", "return_hour", "return_sno", "ride_duration_seconds"]].to_string())
    print("trips with return_hour < borrow_hour:", int((rh < bh).sum()))
    return bad


def check_duplicates(tr):
    """The 227 removed rows cannot be seen. What can be tested is whether the
    remaining identical rows exceed chance. Within one (stations, hours, vehicle
    type) cell, pairs whose durations differ by exactly 1 s estimate how many
    same-second pairs chance alone would give: about half as many."""
    # Integer codes keep this step near 1 GB instead of grouping on strings.
    codes = pd.DataFrame({c: pd.factorize(tr[c], use_na_sentinel=False)[0].astype(np.int32) for c in tr.columns if c != "ride_duration_seconds"})
    codes["ride_duration_seconds"] = tr.ride_duration_seconds.to_numpy()
    dup = int(codes.duplicated().sum())
    key = ["borrow_station_name", "borrow_hour", "return_station_name", "return_hour", "vehicle_type"]
    cell = codes.groupby(key, sort=False).ngroup().to_numpy()
    multi = np.bincount(cell)[cell] >= 2  # a pair needs two trips in one cell
    vc = pd.DataFrame({"cell": cell[multi], "d": codes.ride_duration_seconds.to_numpy()[multi]}).value_counts().rename("k").reset_index()
    del codes
    pairs0 = int((vc.k * (vc.k - 1) // 2).sum())
    near = {}
    for delta in [1, 2, 3]:
        m = vc.merge(vc.assign(d=vc.d + delta), on=["cell", "d"], suffixes=("", "_s"))
        near[delta] = int((m.k * m.k_s).sum())
    chance = near[1] / 2
    cross = tr.borrow_hour.str[:7] != tr.return_hour.str[:7]
    cross_dup = int((tr.duplicated(keep=False) & cross).sum())
    print(f"identical-row pairs (diff 0 s): {pairs0:,}; pairs 1/2/3 s apart: {near}; chance estimate for 0 s: {chance:,.0f}; excess {pairs0 - chance:,.0f}")
    print(f"cross-month trips: {int(cross.sum())}, of which part of an identical-row group: {cross_dup}")
    unchecked(
        "跨月重複旅次已去除 227 筆",
        227,
        f"去重前的逐月檔不在資料夾內。合併後有 {dup:,} 列與另一列所有欄位相同。"
        f"同格內秒數相差 1 秒的配對數推得巧合約 {chance:,.0f} 對，實際 {pairs0:,} 對，超出約 {pairs0 - chance:,.0f} 對。"
        f"跨月旅次 {int(cross.sum())} 筆中有 {cross_dup} 筆屬於相同列群組。",
    )


def list_anomalies(tr):
    rh = tr.return_hour
    late = tr[rh >= "2025-07-01"]
    print(f"trips with return_hour >= 2025-07-01: {len(late)}, with return_sno: {int(late.return_sno.notna().sum())}")
    far = tr[rh >= "2026-01-01"]
    print("trips returned after 2026:")
    print(far[["borrow_hour", "borrow_sno", "return_hour", "return_sno", "ride_duration_seconds"]].to_string())
    d = tr.ride_duration_seconds
    print(f"ride_duration_seconds > 4 h: {int((d > 4 * 3600).sum())}, > 1 day: {int((d > 86400).sum())}, == 0: {int((d == 0).sum())}")


def check_snapshot_range(h, s):
    first, last = s.snapshot_at.min(), s.snapshot_at.max()
    claim("最早快照時間", "2024-05-03 20:47:14", first, first == "2024-05-03 20:47:14")
    claim("最後快照時間", "2025-06-22 23:59:02", last, last == "2025-06-22 23:59:02")
    cov = (h.snapshot_count > 0).mean()
    claim(
        "快照覆蓋 72.3%",
        "72.3%",
        f"{cov:.4%}（定義：hourly 列中 snapshot_count>0 的比例，分母含 2024-05-01..03 與 2025-06-23..30）",
        round(cov * 100, 1) == 72.3,
    )
    late = h.hour >= "2025-06-23 00:00:00"
    claim(
        "2025-06-23..30 有借還、庫存留空",
        "有借還，庫存欄位留空",
        f"借 {h.borrows[late].sum():,}，還 {h.returns[late].sum():,}，snapshot_count>0 的列 {(h.snapshot_count[late] > 0).sum()}，last_available_bikes 非空 {h.last_available_bikes[late].notna().sum()}",
        h.borrows[late].sum() > 0 and (h.snapshot_count[late] == 0).all() and h.last_available_bikes[late].isna().all(),
    )
    blank = h.snapshot_count == 0
    cols = ["empty_snapshot_count", "full_snapshot_count", "last_snapshot_at", "last_total_docks", "last_available_bikes", "last_available_docks"]
    ok = h.loc[blank, cols].isna().all().all() and h.loc[~blank, cols].notna().all().all()
    claim("snapshot_count=0 時 empty/full/last_* 留空", "留空", "符合" if ok else "有例外", ok)
    cut = h.hour <= "2025-06-22 23:00:00"
    print(f"coverage if the denominator stops at 2025-06-22: {(h.snapshot_count[cut] > 0).mean():.2%}")
    mism = (s.available_bikes + s.available_docks) != s.total_docks
    print(f"snapshots where available_bikes + available_docks != total_docks: {int(mism.sum()):,} ({mism.mean():.1%})")
    print("hourly coverage by month:")
    print(h.assign(m=h.hour.str[:7]).groupby("m").snapshot_count.apply(lambda x: round((x > 0).mean(), 3)).to_string())


def check_suspensions(h):
    """README: July 2024 (Gaemi) and October 2024 (Krathon, Kong-rey) had
    service suspensions. Look for 08:00-21:59 hours with zero borrows across
    all stations."""
    tot = h.groupby("hour")[["borrows", "returns"]].sum()
    hr = tot.index.str[11:13].astype(int)
    zero = tot[(hr >= 8) & (hr <= 21) & (tot.borrows == 0)]
    by_day = zero.groupby(zero.index.str[:10]).size()
    print("08-22 hours with zero borrows network-wide, by day:", by_day.to_dict())
    for hour in zero.index[zero.index.str[:10].map(by_day) < 3]:
        print(f"  isolated zero-borrow hour {hour}: returns {int(tot.loc[hour, 'returns'])}")
    full_days = sorted(by_day[by_day >= 14].index)
    ok = full_days == ["2024-07-24", "2024-07-25", "2024-10-02", "2024-10-03", "2024-10-31"]
    claim("2024 年 7 月、10 月颱風停駛", "7 月凱米；10 月山陀兒、康芮", f"08-22 時全網零借車的整天：{', '.join(full_days)}", ok)


def check_readme_example(h, st):
    prev = h[(h.hour == "2025-05-13 15:00:00") & (h.last_snapshot_at >= "2025-05-13 15:30:00") & (h.last_snapshot_at < "2025-05-13 16:00:00")]
    name = st.set_index("sno").station_name.get("500119087")
    claim("讀取範例 2025-05-13 16:00 取得 79 站", 79, len(prev), len(prev) == 79)
    claim("範例 500119087 為臺大總圖書館西南側", "臺大總圖書館西南側", name, name == "臺大總圖書館西南側")


def check_rollups(st, sm, h, s):
    """station_months and stations should be sums of the finer tables."""
    hm = h.assign(month=h.hour.str[:7]).groupby(["month", "sno"])[["borrows", "returns", "snapshot_count"]].sum()
    cmp = sm.set_index(["month", "sno"])[["borrows", "returns", "snapshot_count"]].join(hm, rsuffix="_h")
    bad = {c: int((cmp[c] != cmp[c + "_h"]).sum()) for c in ["borrows", "returns", "snapshot_count"]}
    claim("station_months 月統計 = hourly 加總", "（隱含）", f"不符的站-月數 {bad}", not any(bad.values()))
    sa = sm.groupby("sno")[["borrows", "returns", "snapshot_count"]].sum()
    cmp2 = st.set_index("sno")[["borrows", "returns", "snapshot_count"]].join(sa, rsuffix="_m")
    bad2 = {c: int((cmp2[c] != cmp2[c + "_m"]).sum()) for c in ["borrows", "returns", "snapshot_count"]}
    claim("stations 全期統計 = station_months 加總", "（隱含）", f"不符的站數 {bad2}", not any(bad2.values()))
    sk = s.assign(month=s.snapshot_at.str[:7]).groupby(["month", "sno"]).snapshot_at.agg(["min", "max", "size"])
    cmp3 = sm.set_index(["month", "sno"])[["first_snapshot_at", "last_snapshot_at"]].join(sk)
    has = cmp3["size"].notna()
    bad3 = int(((cmp3["first_snapshot_at"] != cmp3["min"]) | (cmp3["last_snapshot_at"] != cmp3["max"]))[has].sum())
    orphan = len(sk) - int(has.sum())
    claim("station_months 首末快照 = snapshots", "（隱含）", f"不符 {bad3} 個站-月；snapshots 中不在 station_months 的站-月 {orphan}", bad3 == 0 and orphan == 0)
    fl = st.set_index("sno").join(sm.groupby("sno").month.agg(["min", "max"]))
    bad4 = int(((fl.first_month != fl["min"]) | (fl.last_month != fl["max"])).sum())
    claim("stations first_month/last_month = station_months 範圍", "（隱含）", f"不符 {bad4} 站", bad4 == 0)


def recompute_hourly_from_trips(h, tr):
    b = tr[tr.borrow_sno.notna()].groupby(["borrow_sno", "borrow_hour"]).size().rename("borrows_t")
    b.index.names = ["sno", "hour"]
    r = tr[tr.return_sno.notna()].groupby(["return_sno", "return_hour"]).size().rename("returns_t")
    r.index.names = ["sno", "hour"]
    t = pd.concat([b, r], axis=1).fillna(0).astype(int).reset_index()
    m = h[["sno", "hour", "borrows", "returns"]].merge(t, on=["sno", "hour"], how="outer", indicator=True)
    only_t = m[m._merge == "right_only"]
    inh = m[m._merge != "right_only"].fillna({"borrows_t": 0, "returns_t": 0})
    eb = inh.borrows == inh.borrows_t
    er = inh.returns == inh.returns_t
    both = eb & er
    print("\n## hourly vs trips")
    print(f"hourly rows: {len(inh):,}")
    print(f"borrows exact match: {eb.mean():.6%} ({(~eb).sum()} rows differ)")
    print(f"returns exact match: {er.mean():.6%} ({(~er).sum()} rows differ)")
    print(f"both exact match: {both.mean():.6%}")
    print(f"trip (sno, hour) keys not in hourly: {len(only_t)}; borrows {only_t.borrows_t.sum()}, returns {only_t.returns_t.sum()}")
    if len(only_t):
        print(only_t.assign(month=only_t.hour.str[:7]).groupby("month")[["borrows_t", "returns_t"]].sum().to_string())
    diff = inh.assign(db=inh.borrows - inh.borrows_t, dr=inh.returns - inh.returns_t)
    worst = diff[(diff.db != 0) | (diff.dr != 0)].assign(a=lambda x: x.db.abs() + x.dr.abs()).sort_values(["a", "sno", "hour"], ascending=[False, True, True])
    print("largest mismatches (hourly minus trips):")
    print(worst.head(15)[["sno", "hour", "borrows", "borrows_t", "returns", "returns_t"]].to_string())
    claim(
        "hourly 借還 = trips 重算",
        "（隱含）",
        f"借車完全相符 {eb.mean():.4%}，還車完全相符 {er.mean():.4%}；trips 有 {len(only_t)} 個 (站,小時) 不在 hourly",
        both.all(),
    )
    return worst


def recompute_hourly_from_snapshots(h, s, sample_month):
    s = s.sort_values(["sno", "snapshot_at"], kind="mergesort")
    s = s.assign(
        hour=s.snapshot_at.str[:13] + ":00:00",
        is_empty=(s.available_bikes == 0).astype(int),
        is_full=(s.available_docks == 0).astype(int),
    )
    g = s.groupby(["sno", "hour"])
    agg = pd.DataFrame({"snapshot_count_s": g.size(), "empty_s": g.is_empty.sum(), "full_s": g.is_full.sum()})
    last = g.tail(1).set_index(["sno", "hour"])[["snapshot_at", "total_docks", "available_bikes", "available_docks"]]
    last.columns = ["last_snapshot_at_s", "last_total_docks_s", "last_available_bikes_s", "last_available_docks_s"]
    agg = agg.join(last).reset_index()
    m = h.merge(agg, on=["sno", "hour"], how="outer", indicator=True)
    orphan = int((m._merge == "right_only").sum())
    m = m[m._merge != "right_only"].copy()
    m["snapshot_count_s"] = m.snapshot_count_s.fillna(0)
    m["month"] = m.hour.str[:7]
    has = m.snapshot_count > 0
    checks = {
        "snapshot_count": m.snapshot_count == m.snapshot_count_s,
        "empty_snapshot_count": ~has | (m.empty_snapshot_count == m.empty_s),
        "full_snapshot_count": ~has | (m.full_snapshot_count == m.full_s),
        "last_snapshot_at": ~has | (m.last_snapshot_at == m.last_snapshot_at_s),
        "last_available_bikes": ~has | (m.last_available_bikes == m.last_available_bikes_s),
        "last_available_docks": ~has | (m.last_available_docks == m.last_available_docks_s),
        "last_total_docks": ~has | (m.last_total_docks == m.last_total_docks_s),
    }
    print(f"\n## hourly vs snapshots (orphan snapshot hours not in hourly: {orphan})")
    for scope, mask in [(sample_month, m.month == sample_month), ("全期", pd.Series(True, index=m.index))]:
        print(f"[{scope}] rows {int(mask.sum()):,}, rows with snapshots {int((mask & has).sum()):,}")
        for c, ok in checks.items():
            print(f"  {c}: match {ok[mask].mean():.6%}, differ {int((~ok[mask]).sum())}")
    allok = pd.concat(checks, axis=1).all(axis=1)
    claim(
        f"hourly 快照欄位 = snapshots 重算（{sample_month}）",
        "（隱含）",
        f"{allok[m.month == sample_month].mean():.4%} 列七欄全相符",
        allok[m.month == sample_month].all(),
    )
    claim("hourly 快照欄位 = snapshots 重算（全期）", "（隱含）", f"{allok.mean():.4%} 列七欄全相符", allok.all() and orphan == 0)
    if not allok.all():
        print(m.loc[~allok].head(10).to_string())


def main():
    data_dir = Path(sys.argv[1])
    sample_month = sys.argv[2] if len(sys.argv) > 2 else "2025-03"
    st, sm, h, s, tr = load(data_dir)
    check_row_counts(st, sm, h, s, tr)
    check_station_months(st, sm)
    hourly_grid(h, sm)
    check_totals(st, sm, h, tr)
    check_out_of_scope(st, tr)
    check_impossible(tr)
    list_anomalies(tr)
    check_duplicates(tr)
    check_snapshot_range(h, s)
    check_suspensions(h)
    check_readme_example(h, st)
    check_rollups(st, sm, h, s)
    recompute_hourly_from_trips(h, tr)
    recompute_hourly_from_snapshots(h, s, sample_month)

    print("\n## 結論表")
    print("| 項目 | README | 資料 | 判定 |")
    print("|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(x.replace("|", "/") for x in r) + " |")


if __name__ == "__main__":
    main()
