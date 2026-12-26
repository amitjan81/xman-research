import pandas as pd,numpy as np,pickle
from stats import table
R='/home/qa/runtime/data/backtest/datasets/nse_reference/'
IDS=dict(NIFTYBEES=(['INF732E01011','INF204KB14I2'],'2019-12-19',.1),JUNIORBEES=(['INF732E01045'],None,1),GOLDBEES=(['INF732E01102','INF204KB17I5'],'2019-12-19',.01),
 MON100=(['INF247L01031','INF247L01AP3'],'2021-06-17',.1),LTGILTBEES=(['INF204KB1882'],None,1))
def loadetf():
    e=pd.read_parquet(R+'panel/eq.parquet',filters=[('id','in',sum([v[0] for v in IDS.values()],[]))])
    dates=pd.DatetimeIndex(np.sort(pd.read_parquet(R+'panel/eq.parquet',columns=['date']).date.unique()))
    X={}
    for k,(i,d,f) in IDS.items():
        x=e[e.id.isin(i)].sort_values('date').set_index('date').reindex(dates); y=pd.DataFrame(index=dates)
        for c in 'ohl': y[c]=x[c]
        y['c']=x.c.ffill(); y['val']=x.value.fillna(0); y['vwap']=x.value/x.vol; y['div']=x['div'].fillna(0); y['tr']=x.c.notna(); y['f']=x.f.fillna(1.)
        if d: y.loc[d,'f']=f
        F=y.f.cumprod(); y['adj']=y.c/F
        y['ret']=((y.c+y['div'])/(y.c.shift()*y.f)-1).where(y.tr,0).fillna(0)
        y['med']=y.val.rolling(126,min_periods=1).median(); X[k]=y
    return dates,X
def simetf(dates,X,cash,weights,decide,start,cap=.01,slip=7e-4,nav0=1e7,persist=False,nocap=False,notop=None):
    """decide(t, w_now) -> dict name->target weight of NAV, or None"""
    ks=list(weights); T=len(dates); sh={k:0. for k in ks}; A={k:{c:X[k][c].values for c in X[k]} for k in ks}
    c0=nav0; nav=np.full(T,np.nan); nav[start]=nav0; sells={};buys={};W=[]; log=[]
    def order(t,nv):
        nonlocal sells,buys
        w={k:sh[k]*A[k]['c'][t]/nv if sh[k] else 0. for k in ks}; tg=decide(t,w)
        if tg is None: return
        sells,buys={},{}
        for k in ks:
            c=A[k]['c'][t]
            if not np.isfinite(c): continue
            d=np.floor(tg.get(k,0)*nv/c)-sh[k]
            if tg.get(k,0)==0: d=-sh[k]
            if d>0 and not (k=='MON100' and notop is not None and notop.iloc[t]>.03): buys[k]=d
            elif d<0: sells[k]=-d
    order(start,nav0)
    for t in range(start+1,T):
        c0*=cash[t]/cash[t-1]
        for k in ks:
            a=A[k]; f=a['f'][t]
            if f!=1:
                sh[k]/=f
                for z in (sells,buys):
                    if k in z: z[k]/=f
            c0+=sh[k]*a['div'][t]
        def px(k):
            a=A[k]
            if not a['tr'][t] or a['h'][t]<=a['l'][t]: return None
            o,v=a['o'][t],a['vwap'][t]; return v if abs(o/v-1)>.02 else o
        for k in list(sells):
            p=px(k)
            if p is None: continue
            q=min(sells[k],sh[k]) if nocap else min(sells[k],sh[k],np.floor(cap*A[k]['med'][t-1]/p))
            if q<=0: continue
            c0+=q*p*(1-slip-.0000317*1.18)-15.34; sh[k]-=q; sells[k]-=q; log.append((dates[t],k,-q,p))
            if sells[k]<=0: sells.pop(k)
        od=[]
        for k,q in buys.items():
            p=px(k)
            if p is None: continue
            q=q if nocap else min(q,np.floor(cap*A[k]['med'][t-1]/p))
            if q>0: od.append((k,q,p))
        cb=1+slip+.0000317*1.18+.00015; need=sum(q*p*cb for _,q,p in od); sc=min(1,c0/need) if need>0 else 1
        nb={}
        for k,q,p in od:
            q=np.floor(q*sc) if sc<1 else q; sh[k]+=q; c0-=q*p*cb; log.append((dates[t],k,q,p))
            if persist and buys[k]-q>0: nb[k]=buys[k]-q
        buys=nb
        nav[t]=c0+sum(sh[k]*A[k]['c'][t] for k in ks if sh[k]); W.append([dates[t]]+[sh[k]*A[k]['c'][t]/nav[t] if sh[k] else 0. for k in ks]); order(t,nav[t])
    return pd.Series(nav,dates),pd.DataFrame(W,columns=['d']+ks).set_index('d'),pd.DataFrame(log,columns=['d','k','q','p'])
def go(persist=False,nocap=False,X=None,dates=None,fixtop=False):
    if X is None: dates,X=loadetf()
    cash=pd.read_parquet(R+'cash.parquet').cash.reindex(dates).ffill(); per=dates.to_period('M'); me=np.zeros(len(dates),bool); me[:-1]=per[1:]!=per[:-1]
    start=int(np.where(dates<'2011-01-01')[0][-1])
    w1=dict(NIFTYBEES=.2,JUNIORBEES=.15,GOLDBEES=.2)
    def d1(t,w):
        if not me[t]: return None
        off=max(max(abs(w[k]-w1[k]) for k in w1),abs(1-sum(w.values())-.45))
        return w1 if dates[t].month==3 or off>=.05 or t==start else None
    out={'S1':simetf(dates,X,cash.values,w1,d1,start,persist=persist,nocap=nocap)}
    ks=list(IDS); nv=pd.read_parquet(R+'mon100_nav.parquet').nav; nv=nv.where(nv.index>='2021-06-21',nv/10)
    # value series in month-end total-return terms; first traded month-end onward
    ME={k:(X[k].adj/X[k].adj.dropna().iloc[0]) for k in ks}
    tri={k:(1+X[k].ret).cumprod().where(X[k].c.notna()) for k in ks}
    pub=nv.reindex(nv.index.union(dates)).ffill().shift(1).reindex(dates)   # one day old
    adjm=X['MON100'].adj/X['MON100'].adj.dropna().iloc[-1]*X['MON100'].c.iloc[-1]  # price in today's units
    prem=adjm/pub-1; tri['MON100']=pub
    S={}
    for k in ks:
        m=tri[k][me].dropna(); m=m[m.index>='2010-01-01']; S[k]=(m>m.rolling(10).mean())&(m.rolling(10).count()>=10)
    state={k:False for k in ks}; sig=[]
    def d2(t,w):
        if not me[t]: return None
        ch=False
        for k in ks:
            on=bool(S[k].get(dates[t],False))
            if k=='MON100' and on:
                p=prem.iloc[t]
                if p>.10 or (not state[k] and p>.03): on=False
            if on!=state[k]: ch=True; state[k]=on
        sig.append((dates[t],*state.values()))
        return {k:.2 for k in ks if state[k]} if ch or dates[t].month==3 or t==start else None
    out['S2b']=simetf(dates,X,cash.values,{k:.2 for k in ks},d2,start,persist=persist,nocap=nocap,notop=prem if fixtop else None)
    return out,cash,pd.DataFrame(sig,columns=['d']+ks).set_index('d'),prem
if __name__=='__main__':
    o,cash,sig,prem=go(); navs={k:v[0] for k,v in o.items()}
    for n,a in (('_persist',dict(persist=True)),('_nocap',dict(nocap=True))): navs.update({k+n:v[0] for k,v in go(**a)[0].items()})
    print(table(navs,cash).to_string()); print(o['S1'][1].groupby(lambda d:d.year).mean().round(2).T.to_string()); print(o['S2b'][1].groupby(lambda d:d.year).mean().round(2).T.to_string())
    print('prem at ME',prem[sig.index].groupby(sig.index.year).max().round(3).to_dict()); print('orders',{k:len(v[2]) for k,v in o.items()})
    pd.DataFrame(navs).to_csv('nav_etf.csv'); pickle.dump((o,sig),open('etf.pkl','wb'))
