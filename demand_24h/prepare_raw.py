import glob,sys,numpy as np,pandas as pd
sys.path.insert(0,'/home/claude/r2')
from sim import ntu
U=glob.glob('/mnt/user-data/uploads/RL/need*')[0]+'/YouBike_24h/';T='/mnt/user-data/uploads/RL/final project/data/ntu_youbike_202405_202506/ntu_youbike_202405_202506/hourly.csv.gz'
z=np.load(U+'parameters/demand_114x79x24.npz');D=z['date'].tolist();S=list(ntu.stations_by_sno());ix={s:i for i,s in enumerate(S)};ix['OUTSIDE']=79;di={d:i for i,d in enumerate(D)}
assert z['sno'].tolist()==S
r=[]
for f in sorted(glob.glob(U+'monthly_csv/*.csv')):
    x=pd.read_csv(f,encoding='utf-8-sig',dtype=str,usecols=['日期','需求出現時間','原定起點站號','原定目的站號']);t=x['需求出現時間'].str.split(':',expand=True).astype(float)
    r.append(np.c_[x['日期'].map(di),t[0]*3600+t[1]*60+t[2],x['原定起點站號'].map(ix),x['原定目的站號'].map(ix)])
r=np.concatenate(r);h=pd.read_csv(T,encoding='utf-8-sig',dtype={'sno':str},parse_dates=['hour'],usecols=['sno','hour','borrows','returns','last_available_bikes']);h=h[h.sno.isin(S)&(h.hour>='2025-02-28')&(h.hour<'2025-06-23')]
q=h[h.hour>='2025-03-01'];i=(q.hour.dt.normalize()-pd.Timestamp('2025-03-01')).dt.days.values;j=q.sno.map(ix).values;k=q.hour.dt.hour.values
B=np.zeros((114,79,24));R=B.copy();np.add.at(B,(i,j,k),q.borrows);np.add.at(R,(i,j,k),q.returns)
m=pd.read_csv(U+'parameters/midnight.csv',encoding='utf-8-sig',dtype={'sno':str}).pivot(index='date',columns='sno',values='initial').loc[D,S].values.astype(int)
p=h.pivot(index='hour',columns='sno',values='last_available_bikes').sort_index().ffill().sum(axis=1);p.index=p.index+pd.Timedelta(hours=1)
real=p.reindex(pd.date_range('2025-03-01',periods=114*24,freq='h')).ffill().values.reshape(114,24)
np.savez_compressed('raw.npz',day=r[:,0].astype(np.int16),t=r[:,1],o=r[:,2].astype(np.int8),d=r[:,3].astype(np.int8),B=B,R=R,bikes0=m,real=real,dates=D,sno=S,lam=z['lambda_day'],att=z['attempts'])
