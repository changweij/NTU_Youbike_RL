import sys, pandas as pd
for f in sys.argv[1:]:
    d = pd.read_csv(f, dtype={'sno':str}, parse_dates=['infoTime'])
    h = d.groupby(d.infoTime.dt.hour).agg(rows=('sno','size'), stations=('sno','nunique'))
    print(f, 'rows per hour / distinct stations per hour')
    print(' '.join(f"{i}:{r}/{s}" for i,(r,s) in h.iterrows()))
