"""Checker's own stock simulator. Written from the rule text only."""
import sys; sys.path.insert(0,'..')
import numpy as np, pandas as pd
from terms import MERGED, CASH_EXIT
R='/home/qa/runtime/data/backtest/datasets/nse_reference/'
class Mkt:
    def __init__(s,D):
        s.__dict__.update(D); s.T,s.N=s.c.shape
        n=pd.read_parquet(R+'nifty.parquet'); px=n.px
        s.nifty=n.tri.reindex(s.dates).ffill().values
        s.tf=(px>px.rolling(200).mean()).reindex(s.dates).ffill().values
        s.cash=pd.read_parquet(R+'cash.parquet').cash.reindex(s.dates).ffill().values
        per=s.dates.to_period('M'); me=np.zeros(s.T,bool); me[:-1]=per[1:]!=per[:-1]; s.me=np.where(me)[0]
        s.month=s.dates.month.values; s.dom=s.dates.day.values
        s.terms()
        s.slip=np.where(s.rank<=100,10,np.where(s.rank<=200,15,30))/1e4
    def idx(s,sym,at=None):
        # id whose LAST or historical symbol is sym
        k=np.where(s.sym==sym)[0]
        return int(k[0]) if len(k) else None
    def terms(s):
        s.merge={}; s.cashx={}; miss=[]
        hist=pd.read_parquet(R+'panel/eq.parquet',columns=['id','symbol','date']).drop_duplicates(['id','symbol'],keep='last')
        pos={k:i for i,k in enumerate(s.ids)}
        di={d:i for i,d in enumerate(s.dates)}
        def lastday(sym): return di[hist[hist.symbol==sym].date.max()]
        def last(sym):
            h=hist[hist.symbol==sym].sort_values('date'); return pos[h.id.iloc[-1]] if len(h) else None
        for m in MERGED:
            a,b=last(m[0]),last(m[1])
            if a is None or b is None or a==b: miss.append(m[0]); continue
            ex=m[3] if len(m)>3 else 0.
            t0=s.lasti[a]; t1=t0+1
            if t0>=s.T-1: miss.append(m[0]); continue
            while t1<s.T-1 and not s.tr[t1,b]: t1+=1
            par=(m[2]*s.c[t1,b]+ex)/s.c[t0,a]
            if abs(par-1)>.30: miss.append((m[0],round(par,2))); continue
            s.merge[a]=(b,m[2],ex,t0)
        for k,v in CASH_EXIT.items():
            a=last(k)
            if a is None: miss.append(k); continue
            s.cashx[a]=(v if v else s.c[lastday(k),a],lastday(k))
        s.miss=miss
# ---------- signals: return (ordered candidate list, keep mask over ids) at close of t
def sig_s8(M,t,held,n=30,keep=50,rng=None):
    r=M.rank[t]; u=np.where((r<=200)&np.isfinite(M.vol[t])&np.isfinite(M.mom[t]))[0]
    calm=u[np.argsort(M.vol[t,u],kind='stable')[:100]]
    order=calm[np.argsort(-M.mom[t,calm],kind='stable')]
    return pick(order,held,n,keep)
def sig_s11(M,t,held,n=30,keep=90,rng=None):
    r=M.rank[t]; u=np.where((r>100)&(r<=500)&np.isfinite(M.hi[t]))[0]
    order=u[np.lexsort((-np.nan_to_num(M.mom[t,u],nan=-9),-M.hi[t,u]))]
    return pick(order,held,n,keep)
def pick(order,held,n,keep):
    h=set(held); k=[x for x in order[:keep] if x in h][:n]; ks=set(k)
    return k+[x for x in order if x not in ks][:n-len(k)]
# ---------- calendar: list of (t, action) with action in {'reb','exit'}
def calendar(M,months,filt,start,delay=0,offset=None):
    """months: rebalance months; filt: use trend filter; offset 'mid' = filter read at first session on/after the 15th"""
    ev={}; me=[t for t in M.me if t>=start]
    if not filt:
        for t in me:
            if M.month[t] in months or t==start: ev[t]='reb'
    else:
        on=False; chk=list(me)
        if offset=='mid':
            chk=[t for t in range(start,M.T-1) if M.dom[t]>=15 and M.dom[t-1]<15 or t==start]
        cs=set(chk); ms=set(me)
        for t in sorted(cs|ms):
            if t in cs:
                new=bool(M.tf[t])
                if new and not on: ev[t]='reb'
                if on and not new: ev[t]='exit'
                on=new
            if t in ms and on and M.month[t] in months: ev[t]='reb'
    return {t+delay:(a,t) for t,a in ev.items() if t+delay<M.T-1}
def run(M,sig,cal,n=30,start=251,nav0=1e7,cap=.01,slipx=1.,ban=None,trades=False,rng=None,reset=True,nocost=False):
    T,N=M.T,M.N; sh=np.zeros(N); cash=nav0; nav=np.full(T,np.nan); nav[start]=nav0
    sells={}; buys={}; log=[]; turn=0.; ninv=np.zeros(T); hold={}
    if start in cal: sells,buys,_=orders(M,start,cal[start],sig,sh,nav0,n,ban,rng,reset,hold)
    for t in range(start+1,T):
        cash*=M.cash[t]/M.cash[t-1]
        h=np.nonzero(sh)[0]
        # corporate actions
        for k in h:
            if M.f[t,k]!=1.:
                q=1/M.f[t,k]; sh[k]*=q
                if k in sells: sells[k]*=q
                if k in buys: buys[k]*=q
            if M.div[t,k]>0: cash+=sh[k]*M.div[t,k]
        # disappearances
        for k in h:
            if M.tr[t,k]: continue
            if k in M.merge and t>M.merge[k][3]:
                b,ra,ex,_=M.merge[k]
                if M.tr[t,b]:
                    q=sh[k]; sh[b]+=q*ra; cash+=q*ex; sh[k]=0
                    if k in sells: sells[b]=sells.get(b,0)+sells.pop(k)*ra
                    if trades: log.append((t,k,'merge',-q,M.c[t,k])); log.append((t,b,'merge',q*ra,M.c[t,b]))
                continue
            if k in M.cashx and t>M.cashx[k][1]:
                cash+=sh[k]*M.cashx[k][0]
                if trades: log.append((t,k,'cashexit',-sh[k],M.cashx[k][0]))
                sh[k]=0; sells.pop(k,None); continue
            lt=t-1
            while lt>t-21 and not M.tr[lt,k]: lt-=1
            if t-lt>20:
                cash+=sh[k]*M.c[t,k]*.5
                if trades: log.append((t,k,'halfprice',-sh[k],M.c[t,k]*.5))
                sh[k]=0; sells.pop(k,None)
        # sells
        for k in list(sells):
            if sh[k]<=0: sells.pop(k); continue
            if not M.tr[t,k] or M.h[t,k]<=M.l[t,k]: continue
            p=M.vwap[t,k]; q=min(sells[k],sh[k]); lim=cap*np.nan_to_num(M.med[t-1,k])/p
            q=q if q<=lim else np.floor(lim)
            if q<=0: continue
            v=q*p; c=0 if nocost else v*(.001+.0000317*1.18+M.slip[t-1,k]*slipx)+15.34
            cash+=v-c; sh[k]-=q; turn+=v; sells[k]-=q
            if sh[k]<1e-6: sh[k]=0
            if sells[k]<1e-6 or sh[k]==0: sells.pop(k)
            if trades: log.append((t,k,'sell',-q,p))
        # buys, one day only
        if buys:
            od=[]
            for k,q in buys.items():
                if not M.tr[t,k] or M.h[t,k]<=M.l[t,k]: continue
                p=M.vwap[t,k]; q=np.floor(min(q,cap*np.nan_to_num(M.med[t-1,k])/p))
                if q>0: od.append((k,q,p,0 if nocost else .001+.0000317*1.18+.00015+M.slip[t-1,k]*slipx))
            need=sum(q*p*(1+c) for _,q,p,c in od); sc=min(1.,cash/need) if need>0 else 0
            for k,q,p,c in od:
                q=np.floor(q*sc) if sc<1 else q
                if q<=0: continue
                sh[k]+=q; cash-=q*p*(1+c); turn+=q*p
                if trades: log.append((t,k,'buy',q,p))
            buys={}
        h=np.nonzero(sh)[0]; nav[t]=cash+(sh[h]*M.c[t,h]).sum(); ninv[t]=1-cash/nav[t]
        if t in cal: sells,buys,_=orders(M,t,cal[t],sig,sh,nav[t],n,ban,rng,reset,hold)
    out=dict(nav=nav,turn=turn,inv=ninv)
    if trades: out['log']=pd.DataFrame(log,columns=['t','k','kind','q','p'])
    out['hold']=hold
    return out
def orders(M,t,ev,sig,sh,nav,n,ban,rng,reset,hold):
    act,ts=ev; held=np.nonzero(sh)[0]
    if act=='exit': return {k:sh[k] for k in held},{},None
    tgt=sig(M,ts,held,rng=rng)
    if ban is not None: tgt=[k for k in tgt if (t,k) not in ban and k not in ban]
    hold[t]=list(tgt)
    ts_=set(tgt); sells={k:sh[k] for k in held if k not in ts_}; buys={}
    for k in tgt:
        q=np.floor(nav/n/M.c[t,k])
        if sh[k]>0 and not reset: continue
        d=q-sh[k]
        if d>0: buys[k]=d
        elif d<0: sells[k]=-d
    return sells,buys,None
