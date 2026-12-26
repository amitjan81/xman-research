from diag import *
from sim import sig_s11
class O: pass
M=O(); M.rank=D['rank']; M.hi=D['hi']; M.mom=D['mom']
P={k:a for a,k in enumerate(m.ids)}
def show(d,syms):
    a=int(np.where(m.days==pd.Timestamp(d))[0][0]); b=int(np.where(D['dates']==pd.Timestamp(d))[0][0]); h=np.zeros(len(m.ids),bool); o=RE.high52(m,a,h); u=D['ids'][sig_s11(M,b,[],n=400)]; o=list(m.ids[o]); u=list(u)
    print(d,'pool',len(o),len(u),'pool only team',len(set(o)-set(u)),'only mine',len(set(u)-set(o)))
    for s in syms:
        k=np.where(D['sym']==s)[0][0]; i=D['ids'][k]; q=P.get(i); print('  ',s,i,'mine: size',D['rank'][b,k],'hi',round(D['hi'][b,k],4),'pos',u.index(i) if i in u else None,'| team: ',None if q is None else ('size',int(m.rank[a,q]),'hi',round(m.adj[a,q]/m.high[252][a,q],4),'pos',o.index(i) if i in o else None))
show('2010-12-31',['GSKCONS','LINDEINDIA']); show('2013-10-31',['TATASTLBSL','RAJTV']); show('2014-01-31',['AIAENG','TVSMOTOR']); show('2018-12-31',['TVSMOTOR'])
