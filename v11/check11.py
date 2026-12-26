import numpy as np, pandas as pd, json, math
from pathlib import Path
out={}
for v in ('USD','Core','Wide'):
 d=json.load(open('results/'+v+'.json'))
 out[v]={'bounds':d['bounds'],'gaps':d['gaps'],'rows':{}}
 for k,z in d['results'].items():
  w=np.array(z['weekly'])
  t=pd.read_csv('results/'+v+'-'+k+'.csv')
  assert len(t)==z['n'] and len(w)==260
  assert abs(t.net.sum()-w.sum())<1e-6 and abs(z['net']-t.net.sum())<1e-6
  assert abs(z['gross']-t.gross.sum())<1e-6 and abs(z['fees']-t.fees.sum())<1e-6
  assert z['risk']<=.00500001 and (t.cost<=1000/3+1e-6).all()
  assert (t.risk<=1000/600+1e-6).all() and (t.net<=t.gross+1e-8).all()
  assert abs(z['ex5']-t.net.sum()+t.loc[t.net>0,'net'].nlargest(5).sum())<1e-6
  if len(t):
   start=pd.to_datetime(t.decision,utc=True)
   entry=pd.to_datetime(t.entry,utc=True)
   sale=pd.to_datetime(t.exit,utc=True)
   assert (entry-start>=pd.Timedelta(minutes=15)).all() and (entry<=sale).all()
   assert (t.groupby('decision').size()<=3).all()
   s=t.coin.map(dict(BTC=.0005,ETH=.0007,SOL=.00115)).fillna(.0015)
   np.testing.assert_allclose(t.cost,t.qty*t.priceIn*1.006*(1 if k.endswith('limit') else 1+s))
   expected=t.qty*t.priceOut*.994*(1-s)-t.cost
   diff=expected-t.net
   assert (np.minimum(abs(diff),abs(diff-t.qty*t.priceOut*.994*.0005))<1e-6).all()
   dist=(sale-pd.Timestamp('2021-12-06',tz='UTC')).dt.days//7
   if ((entry-pd.Timestamp('2021-12-06',tz='UTC')).dt.days//7==dist).all():
    np.testing.assert_allclose(t.net.groupby(dist).sum().reindex(range(260),fill_value=0),w,atol=1e-6)
  for j,x in zip(['early','last','all'],[w[:208],w[208:],w]):
   assert z[j]['pos']==int((x>1e-6).sum()) and z[j]['hits']==int((x>=50).sum())
   assert abs(z[j]['mean']-x.mean())<1e-6
  out[v]['rows'][k]=[z['n'],z['ordered'],z['net'],w.mean(),z['all']['pos'],z['all']['neg'],z['all']['hits'],z['dd'],z['pf'],z['ex5'],z['last']['pos'],z['last']['mean'],z['double'],z['highfee'],z['gross'],z['fees'],z['gap'],z['halt'],w.max(),z['ci'][0],z['ci'][1]]
def neat(x):
 if isinstance(x,dict):return {k:neat(z) for k,z in x.items()}
 if isinstance(x,list):return [neat(z) for z in x]
 return round(x,5) if isinstance(x,float) else x
print(json.dumps(neat(out),separators=(',',':')))
