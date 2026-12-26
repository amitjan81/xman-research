import numpy as np, pandas as pd
PER=[('2011-18','2011','2018'),('2019-22','2019','2022'),('2023-26','2023','2026'),('2011-22','2011','2022'),('all','2011','2026')]
def st(nav,cash,a,b):
    n=nav.dropna(); i=n.index; k=np.where(i>=a+'-01-01')[0][0]; k=max(k-1,0)
    x=n.iloc[k:]; x=x[:b+'-12-31']; r=x.pct_change().dropna(); rf=cash.reindex(x.index).pct_change().dropna()
    y=(x.index[-1]-x.index[0]).days/365.25
    return (x.iloc[-1]/x.iloc[0])**(1/y)-1,(r-rf).mean()/(r-rf).std()*252**.5,(x/x.cummax()-1).min()
def table(navs,cash):
    rows={}
    for k,v in navs.items():
        rows[k]=[f'{100*c:.1f}/{s:.2f}/{100*d:.0f}' for c,s,d in (st(v,cash,a,b) for _,a,b in PER)]
    return pd.DataFrame(rows,index=[p[0] for p in PER]).T
