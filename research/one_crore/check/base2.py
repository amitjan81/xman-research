import pickle,pandas as pd,numpy as np
from data import load; from sim import *; from stats import table; import etf
M=Mkt(load()); C=pd.Series(M.cash,M.dates); S0=int(np.where(M.dates<'2011-01-01')[0][-1]); print('S0',S0,M.dates[S0])
r={'S8':run(M,sig_s8,calendar(M,(3,6,9,12),True,S0),start=S0,trades=True),'S11u':run(M,sig_s11,calendar(M,range(1,13),False,S0),start=S0,trades=True)}
r['S8']['hold']={k:v for k,v in r['S8']['hold'].items() if v}
pickle.dump(r,open('base_v2.pkl','wb')); N={k:pd.Series(v['nav'],M.dates) for k,v in r.items()}
o=etf.go(fixtop=True)[0]; N['S2b']=o['S2b'][0]; N['S1']=o['S1'][0]; pd.DataFrame(N).to_csv('nav_v2.csv')
f=pd.read_csv('FROZEN_nav_stock.csv',index_col=0,parse_dates=True).S8; print('v1 S8 Jan-Mar 2011:',(f['2010-12-31':'2011-04-01'].iloc[[0,20,-1]]/1e7).round(3).to_dict())
