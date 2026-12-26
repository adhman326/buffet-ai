"""Collect public 15-minute Binance spot candles and signed trade-volume inputs."""
from fetch import *
symbols='BTC ETH SOL ADA LTC DOGE LINK DOT AVAX BCH XLM UNI ATOM ETC XRP'.split()
months11=pd.period_range('2021-07','2026-11',freq='M').astype(str).tolist()
folder=Path('spot');folder.mkdir(exist_ok=True)
def get(it):
 s,m=it
 f=folder/f'{s}-{m}.npy'
 if f.exists():return
 name=f'{s}USDT-15m-{m}'
 url=f'https://data.binance.vision/data/spot/monthly/klines/{s}USDT/15m/{name}.zip'
 for trial in range(3):
  if Path('STOP').exists():raise SystemExit('STOP')
  try:
   dat=req(url).content
   if hashlib.sha256(dat).hexdigest()!=req(url+'.CHECKSUM').text.split()[0]:raise ValueError('digest')
   with zipfile.ZipFile(io.BytesIO(dat)) as z:
    a=pd.read_csv(z.open(name+'.csv'),header=None,usecols=[0,1,2,3,4,5,7,9],dtype='float64').to_numpy()
   a[:,0]/=1e6 if a[0,0]>1e14 else 1e3
   left=int(pd.Timestamp(m+'-01',tz='UTC').timestamp())
   right=int((pd.Timestamp(m+'-01',tz='UTC')+pd.offsets.MonthBegin()).timestamp())
   assert (a[:,0]>=left).all() and (a[:,0]<right).all() and (a[:,0]%900==0).all()
   assert np.isfinite(a).all() and (np.diff(a[:,0])>0).all() and (a[:,3]>0).all()
   assert (a[:,2]>=a[:,[1,4]].max(1)).all() and (a[:,3]<=a[:,[1,4]].min(1)).all()
   assert (a[:,5:]>=0).all() and (a[:,7]<=a[:,5]+1e-8).all()
   np.save(f,a);return
  except Exception as e:
   if trial==2:print('missing',name,str(e)[:90],flush=True)
   else:time.sleep(1+2*trial)
if __name__=='__main__':
 with ThreadPoolExecutor(6) as pool:
  for i,_ in enumerate(pool.map(get,[(s,m) for m in months11 for s in symbols])):
   if i%150==149:print(i+1,flush=True)
 print('Complete',len(list(folder.glob('*.npy'))))
