import os, sys, glob, pandas as pd, numpy as np
root = sys.argv[1]
cov = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coverage_by_day.csv')); full=set(cov.loc[cov.low_bins==0,'day'])
ntu=set()
for f in sorted(glob.glob(f'{root}/data/sites/*.csv')):
    s = pd.read_csv(f, dtype={'sno':str}); ntu |= set(s.loc[s.sarea=='臺大公館校區','sno'])
parts=[]
for f in sorted(glob.glob(f'{root}/data/slots/*.csv')):
    day=f[-14:-4]
    if day not in full: continue
    d = pd.read_csv(f, dtype={'sno':str}, parse_dates=['infoTime'])
    d = d[d.sno.isin(ntu)].sort_values(['sno','infoTime'])
    g = d.groupby('sno')
    d['dr'] = g.available_rent_bikes.diff(); d['dt'] = g.infoTime.diff().dt.total_seconds()/60; d['dtot']=g.total.diff()
    parts.append(d.dropna(subset=['dr']))
x = pd.concat(parts); x = x[(x.dt<=15)&(x.dtot==0)]
x['h']=x.infoTime.dt.hour
band = pd.cut(x.h,[-1,5,8,11,14,17,20,23],labels=['00-05','06-08','09-11','12-14','15-17','18-20','21-23'])
t = x.groupby(band).agg(n=('dr','size'), up8=('dr',lambda s:(s>=8).sum()), down8=('dr',lambda s:(s<=-8).sum()), mean_abs=('dr',lambda s:s.abs().mean()))
t['up8_per_1k']=(t.up8/t.n*1000).round(2); t['down8_per_1k']=(t.down8/t.n*1000).round(2)
print('NTU station intervals <=15 min, total unchanged, full-coverage days:', len(x), 'days', x.infoTime.dt.date.nunique())
print(t.round(3).to_string())
