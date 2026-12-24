"""Official Hubway monthly archives; preserve archive rows, aggregate only local day and user type."""
from pathlib import Path
from zipfile import ZipFile
from datetime import date
import argparse,collections,csv,hashlib,json,urllib.request
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
BASE='https://s3.amazonaws.com/hubway-data/'
def run(folder,download=False):
 folder.mkdir(parents=True,exist_ok=True); path=ROOT/'data/boston_manifest.json'
 old=json.loads(path.read_text())if path.exists()else None
 daily=collections.Counter();manifest=[]
 for y in (2016,2017):
  for mo in range(1,13):
   n=f'{y}{mo:02}-hubway-tripdata.zip';p=folder/n
   if not p.exists() and download:urllib.request.urlretrieve(BASE+n,p)
   sha=hashlib.sha256(p.read_bytes()).hexdigest()
   if old:assert sha==next(a['sha256']for a in old['archives']if a['archive']==n)
   c=collections.Counter();out=0;total=0
   with ZipFile(p)as z:
    member=next(x for x in z.namelist()if x.lower().endswith('.csv')and not x.startswith('__MACOSX'))
    for df in pd.read_csv(z.open(member),usecols=['starttime','usertype'],dtype='string',chunksize=200000):
     t=pd.to_datetime(df.starttime,format='mixed',errors='raise')
     assert not t.isna().any() and not df.usertype.isna().any()
     assert set(df.usertype)<= {'Customer','Subscriber'},set(df.usertype)
     out+=int(((t.dt.year!=y)|(t.dt.month!=mo)).sum())
     for (d,k),v in df.assign(day=t.dt.strftime('%Y-%m-%d')).groupby(['day','usertype']).size().items():daily[d,k]+=int(v)
     c.update(df.usertype.value_counts().to_dict());total+=len(df)
   # Archive month is expected to equal trip start month; fail closed if not.
   assert out==0,(n,out)
   manifest.append(dict(archive=n,url=BASE+n,sha256=sha,size=p.stat().st_size,member=member,rows=total,customer=c['Customer'],subscriber=c['Subscriber']))
   print(n,total,dict(c),flush=True)
 days=sorted({d for d,k in daily}); assert all(date(2016,1,1)<=date.fromisoformat(d)<=date(2017,12,31)for d in days)
 out=ROOT/'data/boston_daily_study.csv'
 with out.open('w',newline='')as f:
  w=csv.writer(f);w.writerow(['date','customer','subscriber'])
  for d in days:w.writerow([d,daily[d,'Customer'],daily[d,'Subscriber']])
 assert sum(daily.values())==sum(a['rows']for a in manifest)
 m=dict(source='Official Hubway archives hosted by Bluebikes; study evidence only',archives=manifest,days=len(days),rows=sum(daily.values()),daily_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),trip_id_available=False)
 if old:assert m==old
 path.write_text(json.dumps(m,indent=2)+'\n'); print('Rows',m['rows'],'observed days',len(days),'hash',m['daily_sha256'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--download',action='store_true');a=p.parse_args();run(a.folder,a.download)
