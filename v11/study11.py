"""Buffet AI V11. Offline, simulated, unlevered spot research only."""
import numpy as np, pandas as pd, warnings, hashlib, json, gc, csv, sys
from numba import njit
from pathlib import Path
from market11 import symbols,months11,folder
from v10 import ts,iso,feed,jobs,assets,D
if not __debug__ or Path("STOP").exists(): raise SystemExit("Stopped")
FIRST=ts('2021-12-06')
BEGIN=ts('2021-07-01')
END=ts('2026-11-30')
W=672
N=W*260
A=(FIRST-BEGIN)//900
assert FIRST+900*N==END
CLOCKS={'weekly':672,'daily':96,'six':24}
SL=np.array([.0005,.0007,.00115]+[.0015]*12)
DEST=Path('results');DEST.mkdir(exist_ok=True)
def sha(x):return hashlib.sha256(x.astype('<f8').tobytes()).hexdigest()
def inputs(venue):
    base='cb' if venue=='USD' else 'bn'
    expected={'cb':('3754976a3224aa38d96788ad242c6eaa9008a0f7e15890afdb1237eb43d66f98',
                    '1f6effddccb305aa8405b71434e7144f631037a758dc808691f2b4bb5b3a1ab1'),
              'bn':('b3d31e83586abb8cf8ac899c6da02c3b6bbf8eb8ece4ae500649b8ec55651542',
                    '76bf827c991097e7754bd59d9758627019adf5e4aba8b251575f0f9992add894')}
    t,x=feed(base);vol=np.full(x.shape[:2],np.nan)
    for s,a,b,_ in jobs(base):
        v=np.load(D/f'{base}-{s}-{a}.npy',allow_pickle=False)
        vol[((v[:,0]-t[0])/900).astype(int),assets.index(s)]=v[:,5]
    assert (sha(x),sha(vol))==expected[base]
    t0=t.searchsorted(BEGIN); t=t[t0:];x=x[t0:];vol=vol[t0:]
    assert t[0]==BEGIN and (np.diff(t)==900).all() and t[-1]+900==ts('2026-12-01')
    size=15 if venue=='Wide' else 3
    if size>3:
        import tempfile
        with tempfile.TemporaryFile(dir=Path.home()) as f:
            p=np.memmap(f,dtype=np.float64,mode='w+',shape=(len(t),size,7))
            p[:]=np.nan
    else:
        p=np.full((len(t),size,7),np.nan)
    if base=='cb':
        p[:,:,:4]=x;p[:,:,4]=vol;p[:,:,5]=vol*x[:,:,3]
    else:
        for k,s in enumerate(symbols[:size]):
            for m in months11:
                a=np.load(folder/f'{s}-{m}.npy',allow_pickle=False)
                ii=((a[:,0]-BEGIN)/900).astype(int)
                assert (t[ii]==a[:,0]).all() and not np.isfinite(p[ii,k,0]).any()
                p[ii,k]=a[:,1:]
        assert np.array_equal(p[:,:3,:4],x,equal_nan=True)
        assert np.array_equal(p[:,:3,4],vol,equal_nan=True)
    if size>3:p.flush()
    return np.asarray(p)

def features(p,step,start=A,end=A+N):
    # t is the open of the first bar after the decision. Only t-1 and earlier enter features.
    t=np.arange(start,end,step)
    z=p[:,:,3]
    def change(n):return z[t-1]/z[t-n-1]-1.
    def sumback(a,n):
        out=np.zeros((len(t),a.shape[1]))
        for col in range(a.shape[1]):
            u=np.r_[0.,np.cumsum(np.nan_to_num(a[:,col]))]
            out[:,col]=u[t]-u[t-n]
        return out
    complete=np.isfinite(z)
    elig=(sumback(complete,2688)>=.99*2688)&(sumback(complete,24)==24)
    elig&=sumback(p[:,:,5],28*96)>=28e6
    # Training and execution share a single causal initial stop definition.
    daily=np.log(z[95::96])
    sig=pd.DataFrame(daily).diff().rolling(14,min_periods=12).std().to_numpy()
    widths=np.clip(sig[t//96-1]*np.sqrt(3),.015,.12)
    elig&=np.isfinite(widths)
    names={}
    if step==672:
        ret=pd.DataFrame(daily).diff()
        best=ret.rolling(28).max().to_numpy()[t//96-1]
        trend=np.log1p(change(2688))-best
        names['leader']=np.where((change(W)>0)&(trend>0),trend/sig[t//96-1],np.nan)
        if z.shape[1]==3:names['control']=np.ones_like(trend)
    elif step==96:
        dr=change(96)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',RuntimeWarning)
            lag=np.nanmedian(np.where(elig,dr,np.nan),axis=1)[:,None]-dr
        names['reversal']=np.where((lag>=.01)&(change(16)>0),lag/widths,np.nan)
    else:
        now=sumback(p[:,:,4],24)
        # Compare the same UTC slot in the four previous weeks.
        old=[]
        for w in range(1,5):
            j=t-W*w
            old.append(np.array([p[i-24:i,:,4].sum(0) for i in j]))
        ref=np.median(np.stack(old),axis=0)
        vol=now/np.where(ref>0,ref,np.nan)
        high=np.array([p[i-24:i,:,1].max(0) for i in t])
        low=np.array([p[i-24:i,:,2].min(0) for i in t])
        loc=(2*z[t-1]-low-high)/np.where(high>low,high-low,np.nan)
        up=(change(24)>0)&(vol>1)
        names['location']=np.where(up&(loc>0),loc*vol,np.nan)
        if np.isfinite(p[0,0,6]) or np.isfinite(p[1,0,6]):
            imbalance=2*sumback(p[:,:,6],24)/np.where(now>0,now,np.nan)-1
            names['flow']=np.where(up&(imbalance>0),imbalance*vol,np.nan)
    for k,v in names.items():names[k]=np.where(elig&np.isfinite(v),v,-np.inf)
    return t,widths,elig,names

@njit(cache=True)
def book(p,t,width,ok,step,sl,fee,mult):
    # Per-dollar outcomes: fill index, exit index, raw buy, raw sale, planned
    # risk fraction, net, gross, exit code, optimistic net with best sale, fee drag.
    b=np.zeros((len(t),p.shape[1],2,10))
    for r in range(len(t)):
        a=t[r];end=a+step-1
        for k in range(p.shape[1]):
            if not ok[r,k]:continue
            s=sl[k]*mult
            for mode in range(2):
                i=a+1;buy=p[i,k,0]
                if not np.isfinite(buy):continue
                if mode==1:
                    lim=p[a-1,k,3]*.9975
                    if buy<=lim:continue
                    while i<a+5 and np.isfinite(p[i,k,0]) and p[i,k,2]>lim*.999:
                        i+=1
                    if i>=a+5 or not np.isfinite(p[i,k,0]):continue
                    buy=lim
                paid=buy*(1+(s if mode==0 else 0))*(1+fee)
                stop=buy*(1-width[r,k])
                risk=1-stop*(1-s-.0005*mult)*(1-fee)/paid
                # A best-price bound can see every high and ignores the stop.
                best=0.
                for h in range(i,end+1):
                    if np.isfinite(p[h,k,1]):best=max(best,p[h,k,1])
                j=i
                while True:
                    op=p[j,k,0]
                    if not np.isfinite(op):
                        while j<len(p) and not np.isfinite(p[j,k,0]):j+=1
                        if j==len(p):raise ValueError('unresolved missing exit')
                        px=p[j,k,0];tag=3
                        break
                    if j==end:
                        px=op;tag=2 if op>stop else 1
                        break
                    if p[j,k,2]<=stop:
                        px=min(op,stop);tag=1
                        break
                    j+=1
                penalty=.0005*mult if (tag==1 or (tag==3 and px<=stop)) else 0.
                sold=px*(1-s-penalty)
                net=sold*(1-fee)/paid-1
                gross=(px-buy)/paid
                cost=fee*(1/(1+fee)+sold/paid)
                opt=max(px,best)*(1-s)*(1-fee)/paid-1
                b[r,k,mode]=np.array([float(i),float(j),buy,px,risk,net,gross,float(tag),opt,cost])
    return b

def oracle(b):
    # Choose the better fill policy per asset and then the best three, with
    # position sizes capped by full initial budgets, ignoring correlation.
    risk=b[:,:,:,4];size=(1000./3)*np.minimum(1.,.005/np.where(risk>0,risk,1.))
    out={}
    for field,label in [(5,'known'),(8,'high')]:
        pnl=(size*np.maximum(0,b[:,:,:,field])).max(axis=2)
        top=np.sort(pnl,axis=1)[:,-3:].sum(1)
        weekly=top.reshape(260,-1).sum(1)
        out[label]=[float(weekly.mean()),int((weekly>=50).sum()),float(weekly.max())]
    return out

def correlation(p,a,k,j):
    m=p[a-W+3:a:4,:,3]
    x=np.diff(np.log(m[:,k]));y=np.diff(np.log(m[:,j]))
    pair=np.isfinite(x+y)
    if pair.sum()<150 or x[pair].std()==0 or y[pair].std()==0:return 1.
    return np.corrcoef(x[pair],y[pair])[0,1]

def simulate(p,t,step,score,b,mode,fee,mult):
    # Decide before reading any future fill or sale. Reserve risk for earlier
    # ranked orders even if a corresponding passive order never gets filled.
    account=1000.;peak=account;dd=0.;daily=account;lock=0
    ledger=[];num=0;interval=np.zeros(N);halt=None;maxrisk=0.
    for r,a in enumerate(t):
        if a<lock:continue
        if (a-A)%96==0:daily=account
        if account<=.98*daily:continue
        rank=np.argsort(-score[r],kind='stable')
        picks=[int(k) for k in rank if np.isfinite(score[r,k])][:3]
        unit=min(1000.,account)/3
        orders=[]
        for ix,k in enumerate(picks):
            peers=sum(correlation(p,a,k,j)>=.65 for j in picks[:ix])
            orders.append((k,.005*unit/(1+peers)))
        spent=0.;before=account;num+=len(orders)
        for k,cap in orders:
            i,j,buy,px,risk,net,gross,tag,opt,fees=b[r,k,mode]
            if i==0:continue
            i,j,tag=map(int,(i,j,tag))
            amount=min(unit,cap/risk)
            if amount/(1+fee)<5:continue
            assert a+1<=i<=j<A+N and a+1<=i<a+5 and amount*risk<=cap+1e-7
            assert net<=opt+1e-8
            slip=SL[k]*mult
            entry=buy*(1+(slip if mode==0 else 0))*(1+fee)
            qty=amount/entry;spent+=amount
            assert abs(qty*(px-buy)-amount*gross)<1e-6
            assert abs(net*amount-(qty*px*(1-slip-(.0005*mult if tag==1 else 0))*(1-fee)-amount))<1e-6 or tag==3
            if mode==1:
                assert p[a+1,k,0]>buy and p[i,k,2]<=buy*.999
                assert abs(buy-p[a-1,k,3]*.9975)<1e-7
            # No mark at an absent price. Carry prior liquidation value to exit.
            marks=p[i:j,k,3]*qty*(1-slip)*(1-fee)-amount
            if not np.isfinite(marks).all():
                marks=pd.Series(marks).ffill().fillna(0.).values
            interval[i-A:j-A+1]+=np.diff(np.r_[0.,marks,amount*net])
            account+=amount*net
            lock=max(lock,j+1)
            maxrisk=max(maxrisk,amount*risk/unit)
            ledger.append([iso(BEGIN+a*900),symbols[k],iso(BEGIN+i*900),iso(BEGIN+j*900),
                           buy,px,amount,qty,net*amount,gross*amount,fees*amount,tag,amount*risk])
        assert spent<=before+1e-6 and account>=0
        trace=before+np.cumsum(interval[a-A:max(a+step,lock)-A])
        assert abs(trace[-1]-account)<1e-6
        high=np.maximum.accumulate(np.r_[peak,trace])[1:]
        peak=high[-1];dd=max(dd,float((1-trace/high).max()))
        if dd>=.05:
            halt=iso(BEGIN+(max(a+step,lock))*900)
            break
    w=interval.reshape(260,W).sum(axis=1)
    net=sum(x[8] for x in ledger)
    assert abs(net-w.sum())<1e-6 and abs(net-(account-1000))<1e-6
    loss=-sum(min(0,x[8]) for x in ledger)
    z=dict(net=net,dd=dd*100,n=len(ledger),ordered=num,halt=halt,gap=sum(x[11]==3 for x in ledger),
           pf=(net+loss)/loss if loss>0 else None,ex5=net-sum(sorted([x[8] for x in ledger if x[8]>0])[-5:]),
           gross=sum(x[9] for x in ledger),fees=sum(x[10] for x in ledger),risk=float(maxrisk))
    return z,w,ledger

def summary(x):
    return dict(mean=float(x.mean()),pos=int((x>1e-6).sum()),neg=int((x< -1e-6).sum()),
        median=float(np.median(x)),hits=int((x>=50).sum()),max=float(x.max()),min=float(x.min()))

def study(venue):
    if Path('STOP').exists():raise SystemExit('Paused')
    p=inputs(venue);result={};bounds={}
    gap=np.isnan(p[A:A+N,:,0]).sum(0).tolist()
    for label,step in CLOCKS.items():
        if Path('STOP').exists():raise SystemExit('Paused')
        t,w,ok,names=features(p,step)
        for cut in [A+104*W,A+208*W]:
            _,short,fvalid,fscores=features(p[:cut],step,end=cut)
            assert np.allclose(short,w[:len(short)],equal_nan=True) and np.array_equal(fvalid,ok[:len(short)])
            for key,g in fscores.items():
                assert np.allclose(g,names[key][:len(g)],equal_nan=True)
        for test,fee,mult in [('base',.006,1.),('double',.006,2.),('highfee',.009,1.)]:
            b=book(p,t,w,ok,step,SL,fee,mult)
            if test=='base':bounds[label]=oracle(b)
            for name,score in names.items():
                for mode in (0,1):
                    key=name+('-limit' if mode else '-market')
                    z,x,ledger=simulate(p,t,step,score,b,mode,fee,mult)
                    if test!='base':
                        result[key][test]=z['net'];continue
                    assert z['net']/260<=bounds[label]['known'][0]+1e-7
                    idx=(np.random.default_rng(1101).integers(0,260,(5000,65,1))+np.arange(4))%260
                    ci=np.percentile(x[idx].mean((1,2)),[2.5,97.5]).tolist()
                    z.update(all=summary(x),early=summary(x[:208]),last=summary(x[208:]),ci=ci,weekly=x.tolist())
                    result[key]=z
                    with (DEST/(venue+'-'+key+'.csv')).open('w',newline='') as stream:
                        writer=csv.writer(stream)
                        writer.writerow('decision coin entry exit priceIn priceOut cost qty net gross fees tag risk'.split())
                        writer.writerows(ledger)
    out=dict(gaps=gap,results=result,bounds=bounds)
    f=DEST/(venue+'.json');f.write_text(json.dumps(out,allow_nan=False))
    print(venue,'verified',len(result),gap,hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)

if __name__=='__main__':
    for vc in sys.argv[1:]:
        assert vc in ('USD','Core','Wide')
        study(vc);gc.collect()
