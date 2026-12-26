import pandas as pd, numpy as np, zipfile, glob, io
R='/home/qa/runtime/data/backtest/datasets/'
e=pd.read_parquet(R+'nse_reference/panel/eq.parquet')
rng=np.random.default_rng(7); days=np.sort(rng.choice(e.date.unique(),22,replace=False))
days=np.unique(np.r_[days,np.array(['2024-07-08','2011-01-03','2026-12-24'],dtype='datetime64[us]')])
old=dict(SYMBOL='symbol',SERIES='series',OPEN='o',HIGH='h',LOW='l',CLOSE='c',TOTTRDQTY='vol',TOTTRDVAL='value',ISIN='isin')
new=dict(TckrSymb='symbol',SctySrs='series',OpnPric='o',HghPric='h',LwPric='l',ClsPric='c',TtlTradgVol='vol',TtlTrfVal='value',ISIN='isin')
for d in days:
    s=pd.Timestamp(d).strftime('%Y-%m-%d'); f=f'{R}nse_bhavcopy/cm/{s[:4]}/{s}.zip'
    try: z=zipfile.ZipFile(f)
    except Exception as x: print(s,'raw missing',x); continue
    r=pd.read_csv(io.BytesIO(z.read(z.namelist()[0]))); r.columns=[c.strip() for c in r.columns]
    r=r.rename(columns=old if 'SYMBOL' in r else new); r['series']=r.series.astype(str).str.strip(); r['symbol']=r.symbol.astype(str).str.strip()
    r=r[r.series.isin(['EQ','BE','BZ'])]
    p=e[e.date==d]
    m=p.merge(r,on=['symbol','series'],how='outer',suffixes=('','_r'),indicator=True)
    b=m[m._merge=='both']; bad={k:int((~np.isclose(b[k],b[k+'_r'],rtol=1e-4,atol=.006)).sum()) for k in ['o','h','l','c','vol','value']}
    lo=m[m._merge=='left_only'].symbol.tolist()[:3]; ro=m[m._merge=='right_only']; 
    print(s,len(p),len(r),'panel-only',(m._merge=='left_only').sum(),lo,'raw-only',len(ro),ro.symbol.tolist()[:3],{k:v for k,v in bad.items() if v},'dupid',p.id.duplicated().sum())
# internal arithmetic
e=e.sort_values(['id','date']); g=e.groupby('id')
pc=g.c.shift(1); rp=e.c/(pc*e.f)-1; rt=(e.c+e['div'])/(pc*e.f)-1; rt2=(e.c/e.f+e['div'])/pc-1
print('ret_px mismatch',(abs(rp-e.ret_px)>1e-6).sum(),'ret(div post)',(abs(rt-e.ret)>1e-6).sum(),'ret(div pre)',(abs(rt2-e.ret)>1e-6).sum(),'n',pc.notna().sum())
print('dup id/date',e.duplicated(['id','date']).sum(),'nan',e[['o','h','l','c','value']].isna().sum().to_dict(),'vwap out of [l,h]',((e.value/e.vol>e.h*1.005)|(e.value/e.vol<e.l*.995)).sum())
a=pd.read_parquet(R+'nse_reference/panel/actions.parquet'); print(a.kind.value_counts().to_dict()); print('f applied in panel',(e.f!=1).sum(),'div rows',(e['div']>0).sum())
big=e[(e.series=='EQ')&(~e.fund)&(e.value>2e7)&((e.ret_px>.35)|(e.ret_px<-.35))]; print('big moves liquid',len(big)); print(big[['date','symbol','c','f','ret_px','gap_days']].to_string(max_rows=60))
