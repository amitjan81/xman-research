import pandas as pd,numpy as np
from stats import st,PER
a=pd.read_csv('FROZEN_nav_stock.csv',index_col=0,parse_dates=True).join(pd.read_csv('FROZEN_nav_etf.csv',index_col=0,parse_dates=True))
C=pd.read_parquet('/home/qa/runtime/data/backtest/datasets/nse_reference/cash.parquet').cash
for k in ('S8','S11u','S2b','S1'):
    x=pd.read_parquet(f'../out/nav_final/{k}__base.parquet'); x.index=pd.to_datetime(x.index); m=a[k].dropna(); t=(1+x.ret).cumprod(); t=pd.concat([pd.Series([1.],[m.index[0]]),t])

    i=m.index.intersection(t.index); rm,rt=m[i].pct_change().dropna(),t[i].pct_change().dropna()
    print(k,'end nav ratio mine/team',round((m[i[-1]]/m[i[0]])/(t[i[-1]]/t[i[0]]),4))
    for n,p,q in PER:
        u,v=st(m[i],C,p,q),st(t[i],C,p,q); print(f'  {n:8} corr {rm[p:q].corr(rt[p:q]):.4f} CAGR {100*u[0]:.1f}/{100*v[0]:.1f} Sharpe {u[1]:.2f}/{v[1]:.2f} DD {100*u[2]:.1f}/{100*v[2]:.1f}')


    d=(m[i].pct_change()-t[i].pct_change()); g=(np.log(m[i]).diff()-np.log(t[i]).diff()); q=g.groupby(g.index.to_period('Q')).sum(); print('  quarters with |log gap|>0.4%:',{str(z):round(100*v,2) for z,v in q[q.abs()>.004].items()})
    print('  avg exposure team',{y:round(v,2) for y,v in x.exposure.groupby(x.index.year).mean().items()} if k in('S8','S2b') else '')
