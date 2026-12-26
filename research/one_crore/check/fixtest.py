from breakit import *
from data import build
D0=load(); D1=build(True,True); M1=Mkt(D1)
for s0,s,d in (('CAPLIPOINT','CAPLIPOINT','2016-10-19'),('BHAGERIA','BHAGERIA','2016-10-26'),('KPRMILL','KPRMILL','2016-11-29'),('KNRCON','KNRCON','2016-12-13'),('DAAWAT','LTFOODS','2017-02-07')):
    k=np.where((D0['sym']==s0)|(D0['sym']==s))[0]
    if not len(k): print(s0,'col not found'); continue
    k=k[0]; a=int(np.where(D0['dates']==d)[0][0]); w=[t for t in M.me if a<=t<a+253]; r=D0['rank'][w,k]; inn=[(str(D0['dates'][t].date()),int(D0['rank'][t,k]),round(D0['hi'][t,k],2),round(D1['hi'][t,k],2)) for t in w if 100<D0['rank'][t,k]<=500]
    print(s,'f raw/fix',D0['f'][a,k],D1['f'][a,k],'month-ends in S11u pool (date,size,score raw,score fixed):',inn)
N={}
for n,m in (('raw',M),('fix',M1)):
    for s,sg in SIG.items():
        r=run(m,sg,CAL[s],start=S0,trades=True); N[f'{s} {n}']=pd.Series(r['nav'],M.dates); 
        if s=='S11u': L=r['log']; print(n,'trades in the five:',L[L.k.isin([np.where(D0['sym']==x)[0][0] for x in ('CAPLIPOINT','BHAGERIA','KPRMILL','KNRCON')])&(L.t.between(1600,2100))].assign(d=lambda z:M.dates[z.t].date,s=lambda z:M.sym[z.k])[['d','s','kind','q']].values.tolist()[:12])
print(table(N,C).to_string()); print({s:float((N[s+' raw']/N[s+' fix']-1).abs().max()) for s in SIG})
