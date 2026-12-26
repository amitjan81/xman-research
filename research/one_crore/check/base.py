import pickle,time,pandas as pd,numpy as np
from data import load; from sim import *; from stats import table
for fix in (False,True):
    M=Mkt(load(fix)); C=pd.Series(M.cash,M.dates)
    if not fix: print('unmatched terms',M.miss)
    st0=int(np.where(M.dates<'2011-01-01')[0][-1]); Q=(3,6,9,12); A=range(1,13)
    t=time.time(); r={}
    r['S8']=run(M,sig_s8,calendar(M,Q,True,st0),start=st0,trades=True); print('sec',time.time()-t)
    r['S11u']=run(M,sig_s11,calendar(M,A,False,st0),start=st0,trades=True)
    r['S11u_noreset']=run(M,sig_s11,calendar(M,A,False,st0),start=st0,reset=False)
    navs={k:pd.Series(v['nav'],M.dates) for k,v in r.items()}; navs['NIFTY']=pd.Series(M.nifty,M.dates)[M.dates[st0]:]
    print('fix' if fix else 'raw'); print(table(navs,C).to_string())
    for k in ('S8','S11u'):
        L=r[k]['log']; yrs=(M.T-st0)/250; print(k,'inv',np.nanmean(r[k]['inv'][st0+1:]).round(3),'turn/yr(1side x nav)',round(sum((L.q.abs()*L.p*(L.kind.isin(['buy']))).values/r[k]['nav'][L.t.values])/yrs,2),L.kind.value_counts().to_dict()); print(L[~L.kind.isin(['buy','sell'])].assign(s=lambda x:M.sym[x.k],d=lambda x:M.dates[x.t].date)[['d','s','kind']].values.tolist()[:24])
    pickle.dump(r,open(f'base_{"fix" if fix else "raw"}.pkl','wb')); pd.DataFrame(navs).to_csv(f'nav_{"fix" if fix else "raw"}.csv')
