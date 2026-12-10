import sys, glob, pandas as pd, numpy as np
root = sys.argv[1]
d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{root}/snapshots/*/*.parquet'))], ignore_index=True)
st = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{root}/stations/*/*.parquet'))], ignore_index=True)
ntu = set(st.loc[st.sarea=='臺大公館校區','sno'])
print('rows', len(d), 'fetches', d.fetched_at.nunique(), 'range', d.fetched_at.min(), d.fetched_at.max(), 'NTU snos', len(ntu))
fe = d.groupby('fetched_at').size()
gaps = pd.Series(sorted(fe.index)).diff().dt.total_seconds()/3600
print('fetches per day median', d.groupby(d.fetched_at.dt.date).fetched_at.nunique().median(), ' fetch gap hours median', gaps.median().round(2), 'max', gaps.max().round(1))
d['lag_min'] = (d.fetched_at - d.info_time).dt.total_seconds()/60
d['feed'] = pd.to_datetime(d.feed_update_time, errors='coerce')
print('feed_update_time lag (min) quantiles', ((d.fetched_at - d.feed).dt.total_seconds()/60).quantile([.05,.5,.95,.99]).round(2).to_dict())
a = d[d.act.astype(str)=='1']
print('act values', d.act.value_counts().to_dict())
a = a.assign(h=a.fetched_at.dt.hour)
g = a.groupby(pd.cut(a.h,[-1,5,9,17,21,23],labels=['00-05','06-09','10-17','18-21','22-23'])).lag_min
print('station info_time lag (min) by fetch hour, act=1:')
print(pd.DataFrame({'n':g.size(),'p50':g.median(),'p90':g.quantile(.9),'share<=1min':g.apply(lambda x:(x<=1.5).mean()),'share<=10min':g.apply(lambda x:(x<=10).mean()),'share>60min':g.apply(lambda x:(x>60).mean())}).round(3).to_string())
print('stale > 1 day share (act=1):', round((a.lag_min>1440).mean(),4), ' stations stale>1day in latest fetch:', int((a[a.fetched_at==a.fetched_at.max()].lag_min>1440).sum()))
diff = a.quantity - a.rent_bikes - a.return_slots
print('quantity != rent+return share', round((diff!=0).mean(),3), ' negative diff share', round((diff<0).mean(),4))
print('diff distribution', diff.clip(upper=10).value_counts().sort_index().to_dict())
n = a[a.sno.isin(ntu)]
dn = n.quantity - n.rent_bikes - n.return_slots
print('NTU: rows', len(n), 'diff!=0 share', round((dn!=0).mean(),3), 'diff/quantity mean', round((dn/n.quantity).mean(),3), 'dist', dn.clip(upper=10).value_counts().sort_index().to_dict())
print('NTU info_time lag p50 by hour band', n.assign(h=n.fetched_at.dt.hour).groupby(pd.cut(n.fetched_at.dt.hour,[-1,5,9,17,21,23])).lag_min.median().round(1).to_dict())
print('seconds-of-minute of info_time (act=1) top5', a.info_time.dt.second.value_counts(normalize=True).head(5).round(3).to_dict())
