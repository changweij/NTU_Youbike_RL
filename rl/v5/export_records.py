"""python3 -m rl.v5.export_records <naive_greedy|greedy|PPO|greedy_PPO>（在 final project/ 底下）：測試週兩週原名單，在官方 sim.world 重播，寫出每個學生的借還和每台貨車的調度。"""
import sys,csv,json,datetime as dt,ctypes as C
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'results_2026-12-23'
import numpy as np
name=sys.argv[1];R=str(ROOT/'rl/v5/runs/2026-12-23')+'/'
if name=='naive_greedy':
    import greedy_naive.evaluate as NV;E=NV.E;pol=NV.any_policy
else:
    from greedy_24h import evaluate as E
    if name=='greedy': pol=E.make(*E.load(ROOT/'greedy_24h/policy_final.npz'))
from sim.world import World,OUTSIDE,StudentSpec
G=E.G
import pandas as pd
ST=pd.read_csv(ROOT.parent/'need model_version1/YouBike_24h/stations.csv',encoding='utf-8-sig',dtype=str);SN=G.table()['sno'].tolist();nm=ST.set_index('sno').station_name.reindex(SN).tolist()
def getlog(w):
    if name in('naive_greedy','greedy'): r=E.episode(E.encode(w,None),pol,log=True);return r['cost'],r['log']
    from rl.v5.ppo import VecEnv,load,policy,D
    s,_=load(R+{'PPO':'S','greedy_PPO':'M2'}[name]+'.npz');e=D.episode(w,None);env=VecEnv(1);x,g,m=env.reset([e]);buf=np.zeros((200000,5));P=C.c_void_p(env.ptr[0]);env.L.env_setlog(P,buf.ctypes.data_as(C.c_void_p),200000)
    while env.live:
        _,_,_,cut=env.step(policy(s['actor'],x,g,m)[0])
        if cut[0]: env.finish(0)
        x,g,m=env.obs()
    return env.info(0)['cost'],buf[:env.L.env_nlog(P)]
def replay(monday,log):
    t,o,d,b0=G.week(monday,None);side=lambda s:OUTSIDE if s==79 else int(s)
    cfg=E.ntu.config(t0=0.,t1=G.DAYS*G.DAY,bikes0=tuple(b0.tolist()),riders='fastest');w=World(cfg,[StudentSpec(float(a),side(b),side(c),'app') for a,b,c in zip(t,o,d)]);st=cfg.stations
    far={s:E.drive_to(cfg,st[s].node) for s in range(79) if st[s].node is not None}
    def step(i,g):
        n=w.vehicles[i].node;return 'EDGE',min((cfg.edges[e].length_m+far[g][m],e) for e,m in ((e,cfg.edges[e].v if cfg.edges[e].u==n else cfg.edges[e].u) for e in w.adj[n]))[1]
    todo={i:iter(log[log[:,1]==i]) for i in range(4)};goal={};cur={};at={i:E.cworld().start for i in range(4)};out=[]
    def close(i):
        if i not in cur: return
        r=cur.pop(i);v=w.vehicles[i];c=r['c'];r.update(t1=w.t,load1=v.load,m=v.meters-r['m0'])
        if c==0: at[i]=r['a']
        s=r['s'];r['b1']=w.bikes[s] if s is not None else None;out.append(r)
    while True:
        ready=w.advance()
        if not ready: break
        for i in ready:
            g=goal.get(i)
            if g is not None and w.vehicles[i].node!=st[g].node: w.command(i,step(i,g));continue
            goal[i]=None;close(i);q=next(todo[i]);tt,_,c,a,k=q;c,a,k=int(c),int(a),int(k);assert abs(tt-w.t)<1e-6
            s=a if c!=3 else None;cur[i]=dict(i=i,t0=w.t,c=c,a=a,k=k,s=s,frm=at[i],load0=w.vehicles[i].load,m0=w.vehicles[i].meters,b0=w.bikes[s] if s is not None else None)
            if c==0: goal[i]=a;w.command(i,step(i,a))
            else: w.command(i,('WAIT',float(k)) if c==3 else ('LOAD' if c==1 else 'UNLOAD',a,k))
    for i in list(cur):      # 週五 24:00 前下的最後一個指令：裝卸會做完，開車則停在半路
        r=cur[i];v=w.vehicles[i];r.update(t1=r['t0']+60+10*r['k'] if r['c'] in(1,2) else None,load1=v.load,m=v.meters-r['m0'],b1=None);out.append(r)
    left=sum(1 for i in range(4) for _ in todo[i]);return w,out,left,cur
f1=open(f'{OUT}/{name}_借還紀錄.csv','w',newline='',encoding='utf-8-sig');f2=open(f'{OUT}/{name}_調度紀錄.csv','w',newline='',encoding='utf-8-sig');A,B=csv.writer(f1),csv.writer(f2)
A.writerow('學生編號,出現時間,想借站號,想借站名,想還站號,想還站名,結果,實際借車站號,實際借車站名,借車時間,實際還車站號,實際還車站名,還車時間,抵達時間,通勤秒數,走路公尺,騎車公尺,是否在原站借到,是否在原站還車'.split(','))
B.writerow('貨車,序號,開始時間,結束時間,動作,出發站號,出發站名,目標站號,目標站名,計畫台數,實際台數,車上台數_前,車上台數_後,該站車數_前,該站車數_後,行駛公尺'.split(','))
tot={}
for wk in G.TEST:
    cost,log=getlog(wk);w,out,left,cur=replay(wk,log);T0=dt.datetime.fromisoformat(wk);ts=lambda x:'' if x is None else (T0+dt.timedelta(seconds=round(x,1))).strftime('%Y-%m-%d %H:%M:%S')
    sid=lambda s:('','') if s is None else ('校外','校外') if s==OUTSIDE else (SN[s],nm[s])
    c=0.;cnt={}
    for n,u in enumerate(w.students):
        x=u.done_t-u.spec.t;c+=x;p=u.spec;res='從校外騎入' if p.origin==OUTSIDE else '全程走路' if u.borrow_station is None else '借到車';cnt[res]=cnt.get(res,0)+1
        o1=res=='借到車' and u.borrow_station==p.origin;o2=u.return_station is not None and u.return_station==p.dest
        A.writerow([f'{wk}_{n+1}',ts(p.t),*sid(p.origin),*sid(p.dest),res,*(sid(u.borrow_station)),ts(u.borrow_t),*sid(u.return_station),ts(u.return_t),ts(u.done_t),round(x,1),round(u.walked_m),round(u.ridden_m),'' if p.origin==OUTSIDE else '是' if o1 else '否','' if res=='全程走路' else '是' if o2 else '否'])
    out.sort(key=lambda r:(r['t0'],r['i']));seq={};ld=0
    for r in out:
        i=r['i'];seq[i]=seq.get(i,0)+1;act=['開車','裝車','卸車','等待'][r['c']];real=abs(r['load1']-r['load0']) if r['c'] in(1,2) else '';ld+=real or 0
        plan='' if r['c']==3 else (('裝 ' if r['k']<0 else '卸 ')+str(abs(r['k'])) if r['c']==0 else r['k'])
        B.writerow([i+1,f'{wk}_{seq[i]}',ts(r['t0']),ts(r['t1']),act,*sid(r['frm']),*sid(r['s']),plan,real,r['load0'],r['load1'],'' if r['b0'] is None else r['b0'],'' if r['b1'] is None else r['b1'],round(r['m'])])
    ok=abs(c-cost)<1e-2;tot[wk]=dict(cost=c,match=bool(ok),diff=float(c-cost),students=len(w.students),result=cnt,dispatch=len(out),moved=ld,moved_world=sum(v.moved for v in w.vehicles),unfinished=len(cur),left=left);print(name,wk,tot[wk],flush=True)
tot['km']=0;json.dump(tot,open(f'{OUT}/{name}.json','w'))
print(name,'合計小時',round(sum(q['cost'] for q in tot.values())/3600,1))
