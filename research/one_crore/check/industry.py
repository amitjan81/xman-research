import pickle,requests,json,time,numpy as np
from concurrent.futures import ThreadPoolExecutor
from data import load
D=load(); r=pickle.load(open('FROZEN_base.pkl','rb')); ks=sorted({x for s in ('S8','S11u') for v in r[s]['hold'].values() for x in v})
def g(k):
    s=D['sym'][k]
    for a in range(3):
        try:
            q=requests.get('https://query2.finance.yahoo.com/v1/finance/search',params=dict(q=s+'.NS',quotesCount=3,newsCount=0),headers={'User-Agent':'Mozilla/5.0'},timeout=15)
            if q.status_code==200:
                for z in q.json().get('quotes',[]):
                    if z.get('symbol')==s+'.NS': return s,(z.get('sector'),z.get('industry'))
                return s,None
            time.sleep(3)
        except Exception: time.sleep(2)
    return s,None
with ThreadPoolExecutor(6) as e: I=dict(e.map(g,ks))
json.dump(I,open('industry.json','w')); print(len(I),sum(v is None or v[1] is None for v in I.values()),list(I.items())[:3])
