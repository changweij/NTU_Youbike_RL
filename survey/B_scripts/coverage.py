import sys, glob, os, pandas as pd, numpy as np
root = sys.argv[1]
ntu = set()
for f in sorted(glob.glob(f'{root}/data/sites/*.csv')):
    s = pd.read_csv(f, dtype={'sno':str})
    ntu |= set(s.loc[s.sarea=='臺大公館校區','sno'])
out = []
for f in sorted(glob.glob(f'{root}/data/slots/*.csv')):
    day = os.path.basename(f)[:10]
    d = pd.read_csv(f, dtype={'sno':str}, usecols=['sno','infoTime'], parse_dates=['infoTime'])
    b = (d.infoTime.dt.hour*6 + d.infoTime.dt.minute//10)
    cnt = np.bincount(b, minlength=144)
    low = cnt < 20
    # longest run of low bins
    run = best = 0
    for x in low:
        run = run+1 if x else 0; best = max(best, run)
    dn = d[d.sno.isin(ntu)]
    out.append(dict(day=day, rows=len(d), stations=d.sno.nunique(), ntu_st=dn.sno.nunique(), ntu_rows=len(dn),
        first=d.infoTime.min().strftime('%H:%M'), last=d.infoTime.max().strftime('%H:%M'),
        low_bins=int(low.sum()), longest_low_h=best/6, wrongdate=int((d.infoTime.dt.strftime('%Y-%m-%d')!=day).sum())))
r = pd.DataFrame(out)
r.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coverage_by_day.csv'), index=False)
print('NTU-campus snos ever:', len(ntu))
print(r.describe().round(2).to_string())
print('days with longest low run >= 1h:', (r.longest_low_h>=1).sum(), ' >=3h:', (r.longest_low_h>=3).sum(), ' >=6h:', (r.longest_low_h>=6).sum())
print('days with zero low bins:', (r.low_bins==0).sum(), 'of', len(r))
r['month']=r.day.str[:7]
print(r.groupby('month').agg(days=('day','size'), med_rows=('rows','median'), med_ntu_rows=('ntu_rows','median'), days_gap1h=('longest_low_h', lambda x:(x>=1).sum()), med_low_bins=('low_bins','median')).to_string())
print(r.sort_values('longest_low_h', ascending=False).head(15).to_string())
