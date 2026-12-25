"""Validate official Indego archives and aggregate date × duration-class only."""
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import argparse,json,hashlib, pandas as pd, numpy as np
ROOT=Path(__file__).resolve().parents[1]
def run(folder):
 urls=json.loads((ROOT/'data/archive_urls.json').read_text())
 old=ROOT/'data/indego_manifest.json'; prev=json.loads(old.read_text()) if old.exists() else None
 archives=[]; daily=Counter(); allids=[]
 for k,u in sorted(urls.items()):
  p=folder/(k+'.zip');sha=hashlib.sha256(p.read_bytes()).hexdigest()
  if prev:assert sha==next(a['sha256']for a in prev['archives']if a['quarter']==k)
  with ZipFile(p)as z:
   members=[n for n in z.namelist() if n.lower().endswith('.csv') and not n.startswith('__MACOSX')]
   assert len(members)==1,(k,members)
   df=pd.read_csv(z.open(members[0]),usecols=['trip_id','start_time','plan_duration','passholder_type'])
  assert df.trip_id.notna().all() and df.trip_id.is_unique,(k,'duplicate or null trip_id')
  dt=pd.to_datetime(df.start_time,format='mixed',errors='raise')
  assert dt.notna().all() and (dt.dt.year==int(k[:4])).all() and (dt.dt.quarter==int(k[-1])).all(),(k,dt.min(),dt.max())
  durations=pd.to_numeric(df.plan_duration,errors='coerce')
  cls=np.select([durations.isin([0,1]),durations>=30],['short','long'],default='excluded')
  dates=dt.dt.strftime('%Y-%m-%d')
  for (d,c),v in pd.DataFrame({'date':dates,'class':cls}).value_counts().items():daily[(d,c)]+=int(v)
  plan_counts=[{'duration':str(x),'passholder':str(y),'rows':int(n)} for (x,y),n in df[['plan_duration','passholder_type']].value_counts(dropna=False).items()]
  n=Counter(cls)
  archives.append(dict(quarter=k,url=u,sha256=sha,size=p.stat().st_size,member=members[0],rows=len(df),short=n['short'],long=n['long'],excluded=n['excluded'],start=str(dt.min()),end=str(dt.max()),plan_counts=plan_counts))
  allids.append(df.trip_id.to_numpy(dtype='int64'))
  print(k,len(df),dict(n),[(r['duration'],r['passholder'])for r in plan_counts],flush=True)
 ids=np.concatenate(allids);assert len(np.unique(ids))==len(ids),'cross-archive duplicate IDs'
 days=sorted(set(d for d,c in daily));out=ROOT/'data/indego_daily_study.csv'
 pd.DataFrame([dict(date=d,short=daily[d,'short'],long=daily[d,'long'],excluded=daily[d,'excluded'])for d in days]).to_csv(out,index=False)
 assert sum(daily.values())==len(ids)==sum(a['rows']for a in archives)
 m=dict(source='Official City of Philadelphia Indego trip data',source_page='https://www.rideindego.com/about/data/',dates=len(days),rows=len(ids),short=sum(a['short']for a in archives),long=sum(a['long']for a in archives),excluded=sum(a['excluded']for a in archives),archives=archives,unique_trip_ids=True,daily_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),provider_link_issue='2023 Q4 listed link instead pointed to 2024 Q3; restored official-host 2024/01 URL and verified all rows date to 2023 Q4')
 if prev:assert m==prev
 old.write_text(json.dumps(m,indent=2)+'\n')
 print('TOTAL',m['rows'],'days',len(days),'excluded',m['excluded'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder',type=Path);run(p.parse_args().folder)
