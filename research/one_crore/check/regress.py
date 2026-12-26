import pickle,numpy as np,pandas as pd
from breakit import M,C,S0,B
d=pd.read_parquet('/home/qa/runtime/data/backtest/datasets/nse_reference/index_daily.parquet'); d['date']=pd.to_datetime(d.date)
def ser(n): x=d[d['index']==n].drop_duplicates('date').set_index('date').sort_index(); return x
def r(n,a,b):
    x=ser(n); x=x[a:b]; return x.close.pct_change().add(x.div_yield.ffill().fillna(1.)/100/250,fill_value=0).iloc[1:]
mid=pd.concat([r('CNX MIDCAP','2012-02-01','2015-11-06'),r('NIFTY MIDCAP 100','2015-11-06','2016-04-01'),r('NIFTY MIDCAP 150','2016-04-01','2026-12-31')])
j=ser('CNX MIDCAP').close.iloc[-1],ser('NIFTY MIDCAP 100').close.iloc[0]; mid.loc[pd.Timestamp('2015-11-09')]=j[1]/j[0]-1
idx=(1+mid.sort_index()).cumprod()
# equal weight top 200, monthly reset, gross
ew=np.zeros(M.T); w=None
for t in range(S0,M.T):
    if w is not None: g=w*(1+np.nan_to_num(M.ret[t])); ew[t]=g.sum()-1; w=g/g.sum()
    if t in set(M.me) or t==S0: u=M.rank[t]<=200; w=u/u.sum()
ew=pd.Series(np.cumprod(1+ew),M.dates)[M.dates[S0]:]
m=lambda s:s.dropna().resample('ME').last().pct_change().dropna()
cash=m(C); N=m(pd.Series(M.nifty,M.dates)); X=pd.DataFrame({'NIFTY':N-cash,'MID-NIFTY':m(idx)-N,'EW200-NIFTY':m(ew)-N}).dropna()
def nw(y,X,L=3):
    Z=np.c_[np.ones(len(X)),X.values]; b=np.linalg.solve(Z.T@Z,Z.T@y); u=(y-Z@b)[:,None]*Z; S=u.T@u
    for l in range(1,L+1): G=u[l:].T@u[:-l]; S+=(1-l/(L+1))*(G+G.T)
    V=np.linalg.inv(Z.T@Z); return b,b/np.sqrt(np.diag(V@S@V)),1-((y-Z@b)**2).sum()/((y-y.mean())**2).sum()
etf=pd.read_csv('FROZEN_nav_etf.csv',index_col=0,parse_dates=True)
Y={'S8':pd.Series(B['S8']['nav'],M.dates),'S11u':pd.Series(B['S11u']['nav'],M.dates),'S1':etf.S1,'S2b':etf.S2b}
print('months',len(X),X.index[0].date())
for k,v in Y.items():
    for a,b in (('2012','2026'),('2012','2018'),('2019','2022'),('2012','2022'),('2023','2026')):
        i=X[a:b].index; y=(m(v)-cash).reindex(i); be,t,r2=nw(y.values,X.loc[i]); print(k,a+'-'+b,f'alpha {1200*be[0]:.1f}%/yr (t {t[0]:.1f}) betas {be[1:].round(2)} R2 {r2:.2f}')
g=lambda s:(s.iloc[-1]/s.iloc[0])**(365.25/(s.index[-1]-s.index[0]).days)-1
print('EW200 gross CAGR',round(g(ew),3),{(a,b):round(g(ew[a:b]),3) for a,b in (('2011','2018'),('2019','2022'),('2023','2026'))},'MID since 2012-02',round(g(idx),3))
