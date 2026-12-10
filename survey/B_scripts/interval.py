import sys, pandas as pd, numpy as np
sites = pd.read_csv(sys.argv[1], dtype={'sno':str})
ntu = set(sites.loc[sites.sarea=='臺大公館校區','sno'])
print('sites rows', len(sites), 'NTU-campus sites', len(ntu))
for f in sys.argv[2:]:
    d = pd.read_csv(f, dtype={'sno':str}, parse_dates=['infoTime'])
    d = d.sort_values(['sno','infoTime'])
    per = d.groupby('sno').size()
    gaps = d.groupby('sno')['infoTime'].diff().dt.total_seconds().dropna()/60
    dup = d.duplicated(['sno','infoTime']).sum()
    dn = d[d.sno.isin(ntu)]
    gn = dn.groupby('sno')['infoTime'].diff().dt.total_seconds().dropna()/60
    print(f"\n{f}: rows={len(d)} stations={d.sno.nunique()} NTU stations={dn.sno.nunique()} dup(sno,infoTime)={dup}")
    print(f"  infoTime range {d.infoTime.min()} .. {d.infoTime.max()}")
    print(f"  rows/station: median={per.median()} p10={per.quantile(.1)} p90={per.quantile(.9)} max={per.max()}")
    q = gaps.quantile([.05,.25,.5,.75,.95,.99]).round(2).to_dict()
    print(f"  all gap(min) quantiles {q}  mean={gaps.mean():.2f}")
    if len(gn):
        print(f"  NTU gap(min) quantiles {gn.quantile([.05,.25,.5,.75,.95,.99]).round(2).to_dict()} n={len(gn)}")
        print(f"  NTU rows/station median={dn.groupby('sno').size().median()}")
    # seconds-of-minute pattern
    print("  top second-of-minute:", d.infoTime.dt.second.value_counts().head(5).to_dict())
    print("  gap histogram (rounded min):", gaps.round().value_counts().sort_index().head(15).to_dict())
    # total consistency
    inc = (d.total != d.available_rent_bikes + d.available_return_bikes)
    print(f"  total != rent+return: {inc.mean():.3%}; rent+return>total: {(d.available_rent_bikes + d.available_return_bikes > d.total).mean():.3%}")
