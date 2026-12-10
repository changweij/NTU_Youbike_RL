import sys, glob, os, pandas as pd, numpy as np
root = sys.argv[1]
cov = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coverage_by_day.csv'))
full = set(cov.loc[cov.low_bins==0,'day'])
out=[]
for f in sorted(glob.glob(f'{root}/data/slots/*.csv')):
    day = os.path.basename(f)[:10]
    if day not in full: continue
    d = pd.read_csv(f, dtype={'sno':str}, parse_dates=['infoTime']).sort_values(['sno','infoTime'])
    g = d.groupby('sno')['infoTime'].diff().dt.total_seconds()/60
    # does consecutive row differ in counts?
    same = (d.groupby('sno')['available_rent_bikes'].diff()==0) & (d.groupby('sno')['available_return_bikes'].diff()==0) & g.notna()
    day_g = g[(d.infoTime.dt.hour>=8)&(d.infoTime.dt.hour<20)].dropna()
    sec = d.infoTime.dt.second.value_counts(normalize=True)
    out.append(dict(day=day, med_gap=day_g.median(), p10=day_g.quantile(.1), p90=day_g.quantile(.9), share_le10=(day_g<=10.5).mean(),
                    same_counts=same.sum()/g.notna().sum(), top_sec=sec.index[0], top_sec_share=sec.iloc[0]))
r=pd.DataFrame(out); r['month']=r.day.str[:7]
print(r.groupby('month').agg(n=('day','size'), med_gap=('med_gap','median'), p10=('p10','median'), p90=('p90','median'), same=('same_counts','median'), topsec=('top_sec', lambda x: x.mode().iloc[0]), topsec_share=('top_sec_share','median')).round(3).to_string())
r.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gaps_by_day.csv'), index=False)
print(r[r.month.isin(['2025-03','2025-04','2025-05'])].iloc[::3].round(2).to_string())
