# v10.py -- historical and paper research only. No trading endpoints.
from fetch import *
import json
from numba import njit
from math import sqrt
FIRST='2021-12'
BASE=10000.
DESKS=['trend','range','breakout','compression','recovery']
EXTRA=['leader','dip','early','quiet','reset']
def ts(s):return int(pd.Timestamp(s,tz='UTC').timestamp())
def iso(t):return pd.Timestamp(int(t),unit='s').isoformat()+'Z'
def feed(venue):
 pieces=jobs(venue)
 t=np.arange(pieces[0][1],pieces[-1][2],900)
 p=np.full((len(t),3,4),np.nan)
 for s,a,b,_ in pieces:
  v=np.load(D/f'{venue}-{s}-{a}.npy',allow_pickle=False)
  rows=((v[:,0]-t[0])/900).astype(int)
  assert (v[:,0]==t[rows]).all() and (v[:,0]>=a).all() and (v[:,0]<b).all()
  p[rows,assets.index(s)]=v[:,1:5]
 return t,p
def coverage(t,p):
 out={}
 for k,s in enumerate(assets):
  missing=~np.isfinite(p[:,k,0])
  breaks=np.flatnonzero(np.diff(np.r_[False,missing,False].astype(int))).reshape(-1,2)
  out[s]=[int(missing.sum()),len(breaks),max([int(b-a) for a,b in breaks]+[0])]
 return out
def indicators(t,p):
 # Resample only completed closing prices. t[i] is bar open. At i the last
 # available close is i-2. Lower resolution index = floor((i-1)/step)-1.
 n=len(t);assert t[0]%86400==0
 ci=lambda step:np.maximum(-1,(np.arange(n)-1)//step-1)
 def sample(step,v):
  a=np.asarray(v,dtype=float)
  return np.concatenate((a,np.full((1,)+a.shape[1:],np.nan)))[ci(step)]
 close=lambda step:pd.DataFrame(p[step-1::step,:,3])
 d=close(96); h=close(4); q=close(16)
 dayret=np.log(d).diff()
 vol=dayret.rolling(14,min_periods=12).std()
 pct=vol.rolling(120,min_periods=60).rank(pct=True)
 dr=np.log(d).diff(28);week=np.log(d).diff(7)
 breadth=sample(96,(week>0).sum(axis=1));calm=sample(96,pct.mean(axis=1,skipna=False))
 above=sample(96,(d>d.rolling(20,min_periods=18).mean()).sum(axis=1))
 ret=np.log(h).diff()
 corr=np.ones((n,3,3),dtype=np.float32)
 for k in range(3):
  for j in range(k):
   v=ret[k].rolling(168,min_periods=150).corr(ret[j])
   corr[:,k,j]=corr[:,j,k]=np.nan_to_num(sample(4,v),nan=1.)
 sig=np.zeros((n,3),dtype=np.uint16);strict=sig.copy()
 widths=sample(96,(vol*np.sqrt(3)).clip(.015,.12))
 for k in range(3):
  c=sample(96,d[k]);r=sample(96,dr[k]);wk=sample(96,week[k]);v=sample(96,vol[k])
  up=(c>sample(96,d[k].rolling(60,min_periods=56).mean()))&(r>0)
  qk=q[k];fast=sample(16,qk.rolling(6).mean());slow=sample(16,qk.rolling(30).mean())
  four=sample(16,qk);chg=sample(16,np.log(qk).diff(6))
  z=sample(16,(qk-qk.rolling(42).mean())/qk.rolling(42).std().replace(0,np.nan))
  hk=h[k];hour=sample(4,hk);move=sample(4,np.log(hk).diff(3))
  high=sample(4,hk.shift().rolling(72).max());pull=sample(4,hk.rolling(24).min())
  med=sample(4,hk.rolling(24).mean()); rebound=sample(4,hk.shift().rolling(6).max())
  x=sample(1,p[:,k,3]);prev=sample(1,pd.Series(p[:,k,3]).shift())
  valid=(x>prev)&(x>=hour)&np.isfinite(r+v+slow+move+wk+high)&(v>0)
  strong=(x>sample(1,pd.Series(p[:,k,3]).shift().rolling(4).max()))
  leader=wk>=sample(96,week.max(axis=1))
  squeeze=sample(96,pct[k])<=.25
  deep=sample(4,hk.rolling(72).max())/pull>1.06
  push=(hour>rebound)&(move>0)
  broad=(breadth>=2)&(above>=2)
  tests=[
   (up&(fast>slow)&(pull<med)&(hour>med)&(move>0)&(four>slow),(breadth>=2)&(r>.05)),
   ((np.abs(r)<.1)&(z< -1.25)&(hour>rebound)&(move>0),(z< -1.8)&(v>.025)),
   ((hour>high)&(fast>slow)&(chg>0)&(r>0),(breadth==3)&(v>.018)),
   ((calm<=.2)&(above==3)&(breadth==3)&(fast>=slow)&(move>0),calm<=.12),
   ((wk< -np.sqrt(7)*v)&(chg<0)&(hour>rebound)&(move>0),(wk< -1.5*np.sqrt(7)*v)&(breadth==0)),
   (up&broad&leader&(fast>slow)&push&(r>.08),strong),
   (up&deep&(z<0)&push&(hour>med),strong),
   ((calm<.35)&(four>slow)&(breadth>=2)&(hour>high)&(chg>0),strong),
   (squeeze&up&(wk>0)&(fast>=slow)&push, strong),
   ((wk< -np.sqrt(7)*v)&(c>sample(96,d[k].rolling(60,min_periods=56).mean()))&push&(hour>med),strong)]
  for b,(mask,confirm) in enumerate(tests):
   sig[valid&mask,k]|=1<<b
   strict[valid&mask&strong&confirm,k]|=1<<b
 return sig,strict,widths,corr

@njit(cache=True)
def simulate(p,sig,width,corr,lo,hi,mask,style,fee,mult,lag,hedge):
 # Each account is all cash or has one position, no margin. Trade rows below.
 cash=np.full(3,10000.);peak=cash.copy();equity=cash.copy();daily=cash.copy()
 pos=np.zeros(3);stop=np.zeros(3);paid=np.zeros(3);qty=np.zeros(3);w=np.zeros(3)
 until=np.zeros(3,np.int64);opened=until.copy();fam=until.copy();ready=until.copy()
 lost=np.zeros(3,np.bool_);halt=lost.copy();paused=lost.copy()
 tr=np.zeros((hi-lo,11));count=0;curve=np.zeros(hi-lo)
 sl=np.array([.0005,.0007,.00115])*mult
 high=30000.;dd=0.
 for i in range(lo,hi):
  if i%96==0:
   daily[:]=equity;paused[:]=False
  for k in range(3):
   op=p[i,k,0]
   if not np.isfinite(op):
    if pos[k]>0:lost[k]=True
    ready[k]=i+17
    continue
   if pos[k]>0 and (lost[k] or i>=until[k] or op<=stop[k] or i==hi-1):
    hit=op<=stop[k]
    exitp=op*(1-sl[k]-(.0005*mult if hit else 0))*(1-fee)
    profit=qty[k]*(exitp-paid[k]);cash[k]+=profit
    reason=3 if lost[k] else (1 if hit else 2)
    tr[count]=np.array([k*1.,opened[k]*1.,i*1.,fam[k]*1.,pos[k],qty[k],profit,qty[k]*(op-p[opened[k],k,0]),reason*1.,stop[k],op])
    count+=1;pos[k]=0.;lost[k]=False;ready[k]=max(ready[k],(hi if style==4 else i+288 if style==3 else i+96))
  # Size all entries from prior exposures plus fills at this open only.
  for k in range(3):
   op=p[i,k,0];s=i-lag
   if pos[k]>0 or halt[k] or paused[k] or i<ready[k] or i>=hi-96 or not np.isfinite(op):continue
   bits=sig[s,k]&mask
   if bits==0 or not np.isfinite(width[s,k]):continue
   b=0
   while (bits&(1<<b))==0:b+=1
   days=(7,3,5,7,3,7,5,7,7,5)[b]
   if style>=3:days=21 if style==4 else 14
   if style==1:days=2*days
   if style==2:days=3
   w[k]=min(.16,max(.015,width[s,k]*(1.5 if style in (3,4) else 1.25 if style==1 else .65 if style==7 else 1.)))
   stop[k]=op*(1-w[k]);paid[k]=op*(1+sl[k])*(1+fee)
   risk=1-stop[k]*(1-sl[k]-.0005*mult)*(1-fee)/paid[k]
   peers=0
   for j in range(3):
    if pos[j]>0 and corr[s,k,j]>=.65:peers+=1
   riskUSD=min(.005*cash[k]/(1+peers if hedge else 1),cash[k]-.90*peak[k],cash[k]-.98*daily[k])
   cost=min(cash[k],riskUSD/risk)
   if cost<1:continue
   pos[k]=cost;qty[k]=cost/paid[k];opened[k]=i;until[k]=i+days*96;fam[k]=b
  for k in range(3):
   if not np.isfinite(p[i,k,0]):continue
   if pos[k]>0 and p[i,k,2]<=stop[k]:
    sell=stop[k]*(1-sl[k]-.0005*mult)*(1-fee)
    profit=qty[k]*(sell-paid[k]);cash[k]+=profit
    tr[count]=np.array([k*1.,opened[k]*1.,i*1.,fam[k]*1.,pos[k],qty[k],profit,qty[k]*(stop[k]-p[opened[k],k,0]),1.,stop[k],stop[k]])
    count+=1;pos[k]=0.;ready[k]=hi if style==4 else i+288 if style==3 else i+96
   equity[k]=cash[k]
   if pos[k]>0:
    equity[k]+=qty[k]*(p[i,k,3]*(1-sl[k])*(1-fee)-paid[k])
    if style in (5,6,7):
     # Close-confirmed exits at next bar open, stops remain active during each bar.
     gain=p[i,k,3]/p[opened[k],k,0]-1.
     threshold=2.5 if style==5 else 4.
     if gain>=threshold*(w[k]+.014):until[k]=min(until[k],i+2)
     if gain>=w[k]+.014:stop[k]=max(stop[k],paid[k]/((1-sl[k]-.0005*mult)*(1-fee)))
    elif (i+1)%(96 if style>=3 else 16)==0:stop[k]=max(stop[k],p[i,k,3]*(1-w[k]))
   peak[k]=max(peak[k],equity[k])
   if equity[k]<=.9*peak[k]:halt[k]=True
   if equity[k]<=.98*daily[k]:paused[k]=True
  val=equity.sum();curve[i-lo]=val-30000.
  high=max(high,val);dd=max(dd,1-val/high)
 if pos.sum()>0:raise ValueError('Unsettled positions at boundary')
 return tr[:count].copy(),curve,dd
# One-hot family selectors, then fixed multi-strategy portfolios.
SPECS={name:(1<<b,0,False) for b,name in enumerate(DESKS)}
SPECS.update(mix=(31,0,False),selective=(31,0,True),patient=(31,1,True),fast=(31,2,False),
             uptrends=(13,1,False),reversals=(18,0,True))
ORIGINAL=list(SPECS)
SPECS.update({name:(1<<(5+i),3,False) for i,name in enumerate(EXTRA)})
SPECS.update(coiled=(8,3,False),rotation=(13,4,False),priority=(992,4,False),confirmed=(992,3,True),sparse=(8+32+128+256,3,True))
SECOND=[k for k in SPECS if k not in ORIGINAL]
for style in (5,6,7):
 for label,bits,strict in [('broad',31,False),('filtered',31,True),('follow',13,False),('basebreak',8+32+128+256,False),('strength',992,True)]:
  SPECS[label+str(style)]=(bits,style,strict)
def months(venue):
 return pd.period_range('2020-12' if venue=='bn' else FIRST,'2026-11',freq='M').astype(str).tolist()
def one(t,p,features,month,key,stress='base'):
 start=ts(month+'-01');end=int((pd.Timestamp(start,unit='s',tz='UTC')+pd.offsets.MonthBegin()).timestamp())
 lo,hi=np.searchsorted(t,[start,end]);assert t[lo]==start and t[hi-1]+900==end
 if key=='cash':return np.zeros((0,11)),np.zeros(hi-lo),0.
 mask,style,tight=SPECS[key]
 a,b,w,r=features
 result=simulate(p,b if tight else a,w,r,lo,hi,mask,style,.009 if stress=='cost' else .006,2. if stress=='slip' else 1.,int(stress=='delay'),stress!='nocorr')
 tr,c,dd=result
 assert abs(tr[:,6].sum()-c[-1])<1e-6 and np.isfinite(c).all()
 return result
def training(t,p,features):
 # Fit by previous 12 completed calendar months only. Refit every month.
 hist={k:[] for k in SPECS};paths={'walk':{},'gated':{},'adapt':{},'guard':{}}
 for m in months('bn'):
  if m>=FIRST:
   ranks=[]
   for k,rows in hist.items():
    last=rows[-12:];x=np.array([r[0] for r in last])
    score=x.mean()-.5*x.std()+.25*x.min()+.25*np.median(x)
    ranks.append((score,k))
   score,k=max(pair for pair in ranks if pair[1] in ORIGINAL)
   paths['walk'][m]=k;paths['gated'][m]=k if score>0 else 'cash'
   # New monthly comparison uses only the later family plus cash for guard.
   ranked=[]
   for code,rows in hist.items():
    if code not in SECOND:continue
    x=np.array([r[0] for r in rows[-12:]])
    score=x.mean()+.5*np.median(x)-.25*np.maximum(-x,0).mean()-max(x.max(),0)/24
    ranked.append((score,code))
   score,which=max(ranked)
   paths['adapt'][m]=which;paths['guard'][m]=which if score>0 else 'cash'
  for key in hist:
   tr,c,_=one(t,p,features,m,key);hist[key].append([float(c[-1]),len(tr)])
 return paths

def summary(tr,x,draw):
 a=tr[:,6];loss=-a[a<0].sum()
 return dict(n=len(a),wins=int((a>0).sum()),pos=int((x>1e-6).sum()),neg=int((x< -1e-6).sum()),hits=int((x>=532.75).sum()),
             mean=float(x.mean()),median=float(np.median(x)),min=float(x.min()),max=float(x.max()),net=float(x.sum()),
             gross=float(tr[:,7].sum()),cost=float(tr[:,7].sum()-x.sum()),dd=float(draw*100),
             pf=float(a[a>0].sum()/loss) if loss>0 else None,ex5=float(a.sum()-np.sort(a[a>0])[-5:].sum()),
             gaps=int((tr[:,8]==3).sum()),by=[float(a[tr[:,0]==k].sum()) for k in range(3)])
def boot(x):
 # 3-month circular blocks retain local dependence and all-asset co-movement.
 rng=np.random.default_rng(10010);idx=rng.integers(0,len(x),(5000,20,1))
 y=x[((idx+np.arange(3))%len(x)).reshape(5000,-1)]
 return dict(meanCI=np.percentile(y.mean(1),[2.5,97.5]).tolist(),
             positiveCI=np.percentile((y>1e-6).mean(1),[2.5,97.5]).tolist(),
             losingFraction=float((y.mean(1)<0).mean()))
def evaluate(t,p,feat,path,stress='base',ledger=None):
 trades=[];x=[];dd=0.;balance=peak=30000.;last=0.;monthly={}
 for j,m in enumerate(months('cb')):
  key=path[m];tr,c,draw=one(t,p,feat,m,key,stress)
  usd=balance+c;high=np.maximum.accumulate(np.r_[peak,usd])[1:]
  dd=max(dd,float((1-usd/high).max()));peak=high[-1];balance=usd[-1]
  x.append(c[-1]);trades.append(tr)
  monthly[m]=[key,float(c[-1]),len(tr),float(draw*100)]
  if ledger is not None:
   for k,i,o,b,amt,qty,net,gross,reason,stop,px in tr:
    ledger.append([m,key,assets[int(k)],(DESKS+EXTRA)[int(b)],iso(t[int(i)]),iso(t[int(o)]),amt,qty,net,gross,int(reason),px])
  if j==47:dev=summary(np.vstack(trades),np.array(x),dd)
  if j==47:last=sum(map(len,trades))
 a=np.vstack(trades);v=np.array(x)
 out=summary(a,v,dd);out.update(boot(v))
 out['early']=dev;out['latest']=summary(a[last:],v[48:],max(u[3] for u in list(monthly.values())[48:])/100)
 out['monthly']=monthly
 out['pass']=bool(out['pos']>=42 and out['mean']>=532.75 and out['median']>=300 and out['dd']<=5 and out['n']>=300 and
             (out['pf'] or 0)>=1.5 and out['ex5']>0 and out['latest']['pos']>=9 and out['latest']['median']>=300 and out['latest']['mean']>=532.75)
 return out
def process(venue):
 t,p=feed(venue);idx=t>=ts(FIRST+'-01');cov=coverage(t[idx],p[idx])
 digest=hashlib.sha256(p.astype('<f8').tobytes()).hexdigest()
 print(venue,cov,digest,flush=True)
 feat=indicators(t,p)
 if venue=='bn':
  paths=training(t,p,feat);Path('paths.json').write_text(json.dumps(paths))
 else:paths=json.loads(Path('paths.json').read_text())
 paths.update({k:dict.fromkeys(months('cb'),k) for k in SPECS})
 scores={};stresses={}
 for key,path in paths.items():
  ledger=[];scores[key]=evaluate(t,p,feat,path,ledger=ledger)
  pd.DataFrame(ledger,columns=['month','rule','coin','family','entry','exit','cost','qty','net','gross','reason','exit_price']).to_csv(venue+'-'+key+'.csv',index=False)
  z=scores[key]
  print(key,z['n'],z['pos'],z['hits'],round(z['mean'],2),round(z['median'],2),round(z['dd'],2),round(z['pf'] or 0,2),round(z['ex5'],1),z['pass'],flush=True)
  stresses[key]={s:evaluate(t,p,feat,path,s)['mean'] for s in ['slip','cost','delay','nocorr']}
 out=dict(coverage=cov,hash=digest,scores=scores,stress=stresses)
 Path(venue+'.json').write_text(json.dumps(out,allow_nan=False))
if __name__=='__main__':process(sys.argv[1])
