import json,pickle,numpy as np,pandas as pd,sys
from multiprocessing import Pool
from data import load; from sim import *; from stats import table,st,PER
M=Mkt(load()); C=pd.Series(M.cash,M.dates); S0=int(np.where(M.dates<'2011-01-01')[0][-1]); Q=(3,6,9,12); A=range(1,13)
CAL={'S8':calendar(M,Q,True,S0),'S11u':calendar(M,A,False,S0)}; SIG={'S8':sig_s8,'S11u':sig_s11}
B=pickle.load(open('base_v2.pkl' if __import__('os').environ.get('CHK')=='v2' else 'FROZEN_base.pkl','rb'))
def spells(s):
    """P&L contribution of every continuous holding spell, as a fraction of NAV, from trade log + closes"""
    L=B[s]['log']; nav=B[s]['nav']; out=[]
    for k,g in L.groupby('k'):
        q=np.zeros(M.T); cf=np.zeros(M.T)
        for t,qq,p in zip(g.t,g.q,g.p): cf[t]-=qq*p; q[t]+=qq
        pos=0.; val=np.zeros(M.T); sp=[]; cur=None; pnl=np.zeros(M.T)
        for t in range(g.t.min(),M.T):
            old=pos*M.c[t-1,k] if pos else 0.; pos=pos/M.f[t,k]; dv=pos*M.div[t,k]; pos+=q[t]
            if abs(pos)<1e-6: pos=0.
            v=pos*M.c[t,k] if pos else 0.
            pnl[t]=(v-old+cf[t]+dv)/nav[t-1]
            if (pos>0 or q[t]!=0) and cur is None: cur=t
            if pos==0 and cur is not None: sp.append((cur,t)); cur=None
            if pos==0 and t>g.t.max(): break
        if cur is not None: sp.append((cur,M.T-1))
        for a,b in sp: out.append((M.sym[k],k,a,b,pnl[a:b+1].sum()))
        for t in np.nonzero(pnl)[0]: PN.append((s,k,M.dates[t].year,pnl[t]))
    return pd.DataFrame(out,columns=['sym','k','a','b','pnl']).sort_values('pnl',ascending=False)
PN=[]
def job(a):
    n,s,kw,cal=a; return n,pd.Series(run(M,SIG[s],cal,start=S0,**kw)['nav'],M.dates)
if __name__=='__main__':
    I=json.load(open('industry.json')); J=[]
    for s in ('S8','S11u'):
        f=s=='S8'; mo=Q if f else A
        J.append((s+' base',s,{},CAL[s]))
        for d in (1,5): J.append((f'{s} delay {d}',s,{},calendar(M,mo,f,S0,delay=d)))
        for x in (2,3): J.append((f'{s} slippage x{x}',s,dict(slipx=x),CAL[s]))
        J.append((s+' cap 0.5%',s,dict(cap=.005),CAL[s]))
        sp=spells(s); print(s,'spells',len(sp),'sum pnl/nav',round(sp.pnl.sum(),2),'win',round((sp.pnl>0).mean(),2),'top10 share',round(sp.pnl[:10].sum()/sp.pnl.sum(),3),[(x,str(M.dates[a].date()),round(100*p,1)) for x,a,p in zip(sp.sym[:10],sp.a,sp.pnl)])
        ban=set()
        for _,x in sp[:10].iterrows():
            for t in B[s]['hold']:
                if x.a-1<=t<x.b: ban.add((t,x.k))
        J.append((s+' ex best 10 trades',s,dict(ban=ban),CAL[s]))
        p=pd.DataFrame([z for z in PN if z[0]==s],columns=['s','k','y','pnl']); p['ind']=[(I.get(M.sym[k]) or [None,None])[1] or 'unknown' for k in p.k]
        g=p.groupby(['ind','y']).pnl.sum().sort_values(ascending=False); print(s,'unknown-industry share',round(g.get('unknown',pd.Series([0])).sum()/g.sum(),3)); g=g.drop('unknown',level=0,errors='ignore'); print(g.head(4).round(3).to_dict())
        ind,y=g.index[0]; kk=[k for k in p.k.unique() if (I.get(M.sym[k]) or [None,None])[1]==ind]; ban={(t,k) for t in B[s]['hold'] for k in kk if M.dates[min(t+1,M.T-1)].year==y}
        if y==2011 or True: ban|={(t,k) for t in B[s]['hold'] for k in kk if f and M.dates[t]==M.dates[[u for u in B[s]['hold'] if M.dates[min(u+1,M.T-1)].year<y][-1]]} if y>2011 else set()
        J.append((f'{s} ex {ind} {y}',s,dict(ban=ban),CAL[s]))
        b=B[s]; 
    J.append(('S8 offset Jan',"S8",{},calendar(M,(1,4,7,10),True,S0))); J.append(('S8 offset Feb','S8',{},calendar(M,(2,5,8,11),True,S0)))
    J.append(('S8 mid-month filter','S8',{},calendar(M,Q,True,S0,offset='mid'))); J.append(('S8 no filter','S8',{},calendar(M,Q,False,S0)))
    J.append(('S11u with filter','S11u',{},calendar(M,A,True,S0)))
    with Pool(20) as p: N=dict(p.map(job,J,chunksize=1))
    print(table(N,C).to_string()); pd.DataFrame(N).to_csv('nav_breakit.csv')
