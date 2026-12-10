import sys, glob, pandas as pd, numpy as np
root = sys.argv[1]
ntu=set()
for f in sorted(glob.glob(f'{root}/data/sites/*.csv')):
    s = pd.read_csv(f, dtype={'sno':str}); ntu |= set(s.loc[s.sarea=='臺大公館校區','sno'])
over=rows=mism=0; parts=[]
for f in sorted(glob.glob(f'{root}/data/slots/*.csv')):
    d = pd.read_csv(f, dtype={'sno':str})
    rows += len(d); s = d.available_rent_bikes + d.available_return_bikes
    over += int((s > d.total).sum()); mism += int((s != d.total).sum())
    n = d[d.sno.isin(ntu)]
    parts.append(n.groupby('sno').total.agg(['min','max']).assign(day=f[-14:-4]))
print('rows', rows, 'rent+return>total', over, 'rent+return!=total share', round(mism/rows,4))
p = pd.concat(parts)
chg = p.reset_index().groupby('sno').agg(tmin=('min','min'), tmax=('max','max'))
print('NTU stations', len(chg), 'with total changing over archive:', int((chg.tmin!=chg.tmax).sum()))
print(chg[chg.tmin!=chg.tmax].head(10).to_string())
