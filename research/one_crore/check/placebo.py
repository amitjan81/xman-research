import pickle,numpy as np,pandas as pd
from multiprocessing import Pool
from breakit import M,C,S0,Q,A,CAL,B
from sim import *; from stats import st,PER,table
NP=500
def pool(M,t,kind):
    r=M.rank[t]
    if kind=='S11u': return np.where((r>100)&(r<=500)&np.isfinite(M.hi[t]))[0]
    u=np.where((r<=200)&np.isfinite(M.vol[t])&np.isfinite(M.mom[t]))[0]
    return u[np.argsort(M.vol[t,u],kind='stable')[:100]] if kind=='S8calm' else u
def keepn(s):
    H=B[s]['hold']; ts=sorted(H); o={ts[0]:0}; ex={t for t,(a,_) in CAL[s].items() if a=='exit'}
    for a,b in zip(ts,ts[1:]): o[b]=0 if any(a<x<b for x in ex) else len(set(H[a])&set(H[b]))
    return o
KN={'S8calm':keepn('S8'),'S8top200':keepn('S8'),'S11u':keepn('S11u')}
def one(a):
    kind,seed,wantnav=a; rng=np.random.default_rng([seed,len(kind)]); s=kind[:2] if kind[:2]=='S8' else 'S11u'; kn=KN[kind]
    def sig(M,t,held,rng=None,_r=rng):
        p=pool(M,t,kind); h=np.intersect1d(held,p); k=min(len(h),kn.get(t,0)); keep=_r.choice(h,k,replace=False) if k else np.array([],int)
        if len(p)<30: return []
        rest=np.setdiff1d(p,keep); return list(keep)+list(_r.choice(rest,30-k,replace=False))
    r=run(M,sig,CAL[s],start=S0); v=pd.Series(r['nav'],M.dates); tn=np.nansum(r['turn'])/np.nanmean(r['nav'])/16
    return kind,seed,tn,[st(v,C,x,y) for _,x,y in PER],v.iloc[S0:].resample('ME').last() if wantnav else None
def off(k):
    cal={}; on=False                      # filter read k sessions after each month-end, S8 schedule unchanged
    for t in range(S0,M.T-1):
        if (t-k) in ME or t==S0:
            new=bool(M.tf[t])
            if new and not on: cal[t]=('reb',t)
            if on and not new: cal[t]=('exit',t)
            on=new
        if t in ME and on and M.month[t] in Q: cal[t]=('reb',t)
    return k,pd.Series(run(M,sig_s8,cal,start=S0)['nav'],M.dates)
ME=set(int(x) for x in M.me)
if __name__=='__main__':
    with Pool(22) as p:
        R=p.map(one,[(k,i,True) for k in KN for i in range(NP)],chunksize=5); O=dict(p.map(off,range(0,20)))
    pickle.dump(R,open('placebo.pkl','wb'))
    b={s:[st(pd.Series(B[s]['nav'],M.dates),C,x,y) for _,x,y in PER] for s in ('S8','S11u')}
    tb={s:np.nansum(B[s]['turn'])/np.nanmean(B[s]['nav'])/16 for s in b}
    for k in KN:
        s='S8' if k[:2]=='S8' else 'S11u'; X=np.array([r[3] for r in R if r[0]==k]); print(f'\n{k}: placebo turnover {np.mean([r[2] for r in R if r[0]==k]):.2f} vs real {tb[s]:.2f}')
        for j,(n,_,_) in enumerate(PER):
            c,h,d=X[:,j].T; q=lambda z:'/'.join(f'{v:.3f}' for v in np.percentile(z,[5,50,95]))
            print(f'  {n}: CAGR real {b[s][j][0]:.3f} placebo 5/50/95 {q(c)} pct {100*(c<b[s][j][0]).mean():.1f} | Sharpe {b[s][j][1]:.2f} {q(h)} pct {100*(h<b[s][j][1]).mean():.1f} | DD {b[s][j][2]:.2f} med {np.median(d):.2f}')
    t=table(O,C); print('\nS8 filter read k sessions after month-end'); print(t.to_string())
    for j,(n,x,y) in enumerate(PER): z=np.array([st(v,C,x,y)[:2] for v in O.values()]); print(n,'CAGR min/med/max',z[:,0].min().round(3),np.median(z[:,0]).round(3),z[:,0].max().round(3),'Sharpe',z[:,1].min().round(2),np.median(z[:,1]).round(2),z[:,1].max().round(2),'rank of k=0',(z[:,0]>z[0,0]).sum()+1)
