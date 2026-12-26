import sys,os,time,threading,zipfile,io,hashlib,requests
import numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
assets=['BTC','ETH','SOL']
D=Path('raw');D.mkdir(exist_ok=True)
lock=threading.Lock();last=0
def req(url):
 global last
 if 'coinbase.com/' in url:
  with lock:
   time.sleep(max(0,last+.135-time.monotonic()));last=time.monotonic()
 r=requests.get(url,timeout=14)
 if r.status_code==429:time.sleep(4)
 r.raise_for_status()
 return r
def download(arg):
 sym,a,b,venue=arg
 p=D/f'{venue}-{sym}-{a}.npy'
 if p.exists():return
 for i in range(3):
  try:
   if venue=='cb':
    url=f'https://api.exchange.coinbase.com/products/{sym}-USD/candles?granularity=900&start={a}&end={b-1}'
    v=np.array(req(url).json(),dtype='float64').reshape(-1,6)[:,[0,3,2,1,4,5]]
   else:
    m=pd.Timestamp(a,unit='s').strftime('%Y-%m')
    url=f'https://data.binance.vision/data/spot/monthly/klines/{sym}USDT/15m/{sym}USDT-15m-{m}.zip'
    raw=req(url).content
    if hashlib.sha256(raw).hexdigest()!=req(url+'.CHECKSUM').text.split()[0]:raise ValueError('zip hash')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
     v=pd.read_csv(z.open(f'{sym}USDT-15m-{m}.csv'),header=None,usecols=range(6),dtype='float64').values
    v[:,0]/=1e6 if v[0,0]>1e14 else 1e3
   v=v[(v[:,0]>=a)&(v[:,0]<b)];v=v[v[:,0].argsort()]
   if not (len(v)>0 and np.isfinite(v).all() and (v[:,0]%900==0).all() and (np.diff(v[:,0])>0).all() and (v[:,3]>0).all() and (v[:,2]>=v[:,[1,4]].max(1)).all() and (v[:,3]<=v[:,[1,4]].min(1)).all() and (v[:,5]>=0).all()):raise ValueError('bad candles')
   np.save(p,v);return
  except Exception as e:
   if i==2:print('failure',p,str(e)[:110],flush=True)
   else:time.sleep(1+2*i)
def jobs(venue):
 start='2021-07-01' if venue=='cb' else '2020-10-01'
 ts=[int(d.timestamp()) for d in pd.date_range(start,'2026-12-01',freq='3D' if venue=='cb' else 'MS',tz='UTC')]
 end=int(pd.Timestamp('2026-12-01',tz='UTC').timestamp())
 if ts[-1]!=end:ts.append(end)
 return [(s,a,b,venue) for a,b in zip(ts,ts[1:]) for s in assets]
if __name__=='__main__':
 present=set(os.listdir(D))
 todo=[x for x in jobs(sys.argv[1])[int(sys.argv[3]) if len(sys.argv)>3 else 0:] if f'{x[-1]}-{x[0]}-{x[1]}.npy' not in present][:int(sys.argv[2])]
 with ThreadPoolExecutor(8) as pool:
  for i,_ in enumerate(pool.map(download,todo)):
   if i%150==149:print(i+1,flush=True)
 print('done',len(todo))
