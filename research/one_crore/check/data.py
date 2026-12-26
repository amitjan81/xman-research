"""Checker's own matrices. Rows = sessions, columns = ids. fix=True patches the missing splits found in the audit."""
import pandas as pd, numpy as np, os, pickle
R='/home/qa/runtime/data/backtest/datasets/nse_reference/'
FIX=[('CAPLIPOINT','2016-10-19',.2),('BHAGERIA','2016-10-26',.5),('KPRMILL','2016-11-29',.5),('KNRCON','2016-12-13',.2),('DAAWAT','2017-02-07',.1)]
def build(fix,stock=False):
    e=pd.read_parquet(R+'panel/eq.parquet',columns=['date','symbol','series','o','h','l','c','vol','value','id','f','div','fund'])
    if stock:
        n=e[~e.fund].groupby('date').size(); bad=sorted(set(e.date.unique())-set(n[n>100].index)); print('non-stock sessions dropped',[str(x)[:10] for x in bad]); e=e[~e.date.isin(bad)]
    if fix:
        for s,d,f in FIX:
            m=(e.symbol==s)&(e.date==d); assert m.sum()==1,s; e.loc[m,'f']=f
    dates=np.sort(e.date.unique()); ids=np.sort(e.id.unique().astype(str)); T,N=len(dates),len(ids)
    i=np.searchsorted(dates,e.date.values); j=np.searchsorted(ids,e.id.values.astype(str))
    D=dict(dates=pd.DatetimeIndex(dates),ids=ids)
    def mat(v,fill): 
        a=np.full((T,N),fill,dtype=float); a[i,j]=v; return a
    D['tr']=mat(1.,0)>0; D['c']=pd.DataFrame(mat(e.c,np.nan)).ffill().values
    D['o']=mat(e.o,np.nan); D['h']=mat(e.h,np.nan); D['l']=mat(e.l,np.nan)
    D['val']=mat(e.value,0.); D['vwap']=mat(e.value/e.vol,np.nan); D['f']=mat(e.f,1.); D['div']=mat(e['div'],0.)
    D['eq']=mat((e.series=='EQ').astype(float),0)>0
    D['fund']=np.zeros(N,bool); D['fund'][j[e.fund.values]]=True
    D['fund']|=np.array([s.startswith('INF') for s in ids])
    last=e.sort_values('date').drop_duplicates('id',keep='last').set_index('id').symbol; D['sym']=last.reindex(ids).values.astype(str)
    F=np.cumprod(D['f'],0); D['F']=F; D['adj']=D['c']/F; D['adjh']=D['h']/F
    pc=np.vstack([np.full((1,N),np.nan),D['c'][:-1]])
    D['ret']=np.where(D['tr'],(D['c']+D['div'])/(pc*D['f'])-1,0.)
    # signals
    c=D['c']; first=np.argmax(D['tr'],0); D['first']=first; D['lasti']=T-1-np.argmax(D['tr'][::-1],0)
    age=np.arange(T)[:,None]-first[None,:]+1
    D['med']=pd.DataFrame(D['val']).rolling(126).median().values
    n126=pd.DataFrame(D['tr'].astype(float)).rolling(126).sum().values
    elig=D['eq']&~D['fund'][None,:]&(age>=252)&(n126>=.95*126)
    D['elig']=elig
    m=np.where(elig,D['med'],np.nan); D['rank']=pd.DataFrame(m).rank(axis=1,ascending=False,method='first').values
    # size rank position for any name (slippage)
    r=pd.DataFrame(D['ret']); D['vol']=r.rolling(252,min_periods=240).std().values
    a=D['adj']; mom=np.full((T,N),np.nan); mom[252:]=a[231:-21]/a[:-252]-1; D['mom']=mom
    hi=pd.DataFrame(D['adjh']).rolling(252,min_periods=1).max().values; D['hi']=a/hi
    return D
V2=os.environ.get('CHK')=='v2'
def load(fix=False):
    p=f'/tmp/claude-1003/s/528999478032/scratchpad/cache_{"v2" if V2 else "fix" if fix else "raw"}.pkl'
    if not os.path.exists(p):
        D=build(fix,V2); pickle.dump(D,open(p,'wb'),protocol=4)
    return pickle.load(open(p,'rb'))
if __name__=='__main__':
    for x in (False,True):
        D=load(x); print(D['c'].shape,D['elig'].sum(1)[[260,1000,2000,3000,4000]],D['dates'][[251,252]])
