import sys; sys.path.insert(0,'..'); sys.dont_write_bytecode=True
import numpy as np,pandas as pd
import common as C, engine as G, run_equity as RE
from data import load
m=G.Market(C.load_eq()); i=RE.start(m); h=np.zeros(len(m.ids),bool); D=load(); pos={k:a for a,k in enumerate(D['ids'])}
if __name__=='__main__':
    print('panel first day',m.days[0],'i0',i,m.days[i],'tf',m.tf[i],m.tf[m.me[:16]].astype(int),'elig',m.elig[i].sum(),'age max',np.nanmax(m.age[i]),'mom ok',np.isfinite(m.adj_ret(i,21,252)).sum(),'vol ok',np.isfinite(m.vol[252][i]).sum(),'pool S8',len(RE.lowvol_mom(m,i,h)),'S11',len(RE.high52(m,i,h)))
    for d in ['2010-12-31','2011-06-30','2014-01-31','2019-03-29','2024-06-28']:
        a=int(np.where(m.days==d)[0][0]); b=int(np.where(D['dates']==d)[0][0]); te=set(m.ids[m.elig[a]]); mi=set(D['ids'][D['elig'][b]])
        f=lambda s:[(D['sym'][pos[k]]) if k in pos else k for k in sorted(s)][:8]
        print(d,'elig mine only',len(mi-te),f(mi-te),'team only',len(te-mi),f(te-mi))
        A=pd.Series(m.high[252][a],m.ids); B=pd.Series((D['adj'][b]/D['hi'][b])*1.,D['ids']); x=pd.concat([A/A,B],axis=1)
        sa=pd.Series(m.adj[a]/m.high[252][a],m.ids); sb=pd.Series(D['hi'][b],D['ids']); z=pd.concat([sa,sb],axis=1).dropna(); z=z[(z[0]-z[1]).abs()>1e-6]; z=z[z.index.isin(te&mi)]; print('   52w score differs among eligible',len(z),f(z.index))
