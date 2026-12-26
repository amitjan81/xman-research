import pandas as pd,numpy as np,pickle,requests,json,os,time
from concurrent.futures import ThreadPoolExecutor
from data import load
D=load(); r=pickle.load(open('FROZEN_base.pkl','rb')); T=len(D['dates']); rng=np.random.default_rng(11)
held={k:sorted({x for v in r[k]['hold'].values() for x in v}) for k in ('S8','S11u')}
print({k:len(v) for k,v in held.items()},'union',len(set(held['S8'])|set(held['S11u'])))
pick=sorted(set(rng.choice(held['S8'],90,replace=False))|set(rng.choice(held['S11u'],160,replace=False)))
def get(k):
    s=D['sym'][k]; p=f'yahoo/{s}.json'
    if not os.path.exists(p):
        for a in range(3):
            try:
                q=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(s)}.NS',params=dict(period1=1262304000,period2=1798156800,interval='1d',events='div,split'),headers={'User-Agent':'Mozilla/5.0'},timeout=20)
                if q.status_code==429: time.sleep(5*(a+1)); continue
                open(p,'w').write(q.text); break
            except Exception: time.sleep(2)
    try:
        j=json.load(open(p))['chart']['result'][0]; ts=pd.to_datetime(j['timestamp'],unit='s').tz_localize('UTC').tz_convert('Asia/Kolkata').tz_localize(None).normalize()
        x=pd.DataFrame({'c':j['indicators']['quote'][0]['close'],'a':j['indicators']['adjclose'][0]['adjclose']},index=ts).dropna(); return k,x[~x.index.duplicated()]
    except Exception: return k,None
with ThreadPoolExecutor(6) as ex: Y=dict(ex.map(get,pick))
# holding mask: months in which name was held
H={}
for s in ('S8','S11u'):
    for t,v in r[s]['hold'].items():
        for k in v: H.setdefault(k,set()).add(t)
rows=[];bad=[]
for k in pick:
    x=Y[k]
    if x is None or len(x)<100: rows.append((D['sym'][k],None)); continue
    p=pd.Series(np.cumprod(1+np.nan_to_num(D['ret'][:,k])),D['dates']); p=p[D['tr'][:,k]]
    i=p.index.intersection(x.index); a=p[i]; b=x.a[i]; hm=[t for t in H[k]]
    w=[]
    for t in hm:                          # 21-session windows after each rebalance in which it was held
        d0,d1=D['dates'][t],D['dates'][min(t+21,T-1)]
        if d0 in a.index and d1 in a.index:
            z=(a[d1]/a[d0]-b[d1]/b[d0]); w.append(z)
            if abs(z)>.03: bad.append((D['sym'][k],str(d0.date()),round(a[d1]/a[d0]-1,3),round(b[d1]/b[d0]-1,3)))
    rd=(a.pct_change()-b.pct_change()).abs(); rows.append((D['sym'][k],len(i),np.corrcoef(a.pct_change().iloc[1:],b.pct_change().iloc[1:])[0,1],(rd>.03).sum(),len(w),np.mean(w) if w else np.nan,np.max(np.abs(w)) if w else np.nan))
z=pd.DataFrame([q for q in rows if q[1]],columns=['s','n','cor','big','nw','mean','mx']); print('compared',len(z),'no yahoo',len(rows)-len(z),[q[0] for q in rows if not q[1]][:40])
print(z[['cor','big','mean','mx']].describe(percentiles=[.05,.5,.95]).round(4).to_string()); print('held windows',z.nw.sum(),'bad>3%',len(bad)); print(pd.DataFrame(bad).to_string(max_rows=45)); z.to_csv('audit_yahoo.csv')
