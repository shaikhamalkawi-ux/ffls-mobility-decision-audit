"""Official Divvy quarterly archives -> study-level day counts. No trip records are published."""
from pathlib import Path
import argparse,csv,hashlib,json,collections,urllib.request
from zipfile import ZipFile
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
BASE='https://divvy-tripdata.s3.amazonaws.com/'
def main():
 p=argparse.ArgumentParser();p.add_argument('archive_dir',type=Path);p.add_argument('--download',action='store_true');a=p.parse_args();a.archive_dir.mkdir(parents=True,exist_ok=True)
 daily=collections.Counter(); manifest=[]
 expected_path=ROOT/'data'/'divvy_manifest.json'
 expected=json.loads(expected_path.read_text()) if expected_path.exists() else None
 for y in (2018,2019):
  for q in range(1,5):
   name=f'Divvy_Trips_{y}_Q{q}.zip'; f=a.archive_dir/name
   if not f.exists() and a.download: urllib.request.urlretrieve(BASE+name,f)
   sha=hashlib.sha256(f.read_bytes()).hexdigest()
   if expected: assert sha==next(x['sha256'] for x in expected['archives'] if x['archive']==name),(name,sha)
   with ZipFile(f) as z:
    member=next(x for x in z.namelist() if x.lower().endswith('.csv') and not x.startswith('__MACOSX'))
    header=pd.read_csv(z.open(member),nrows=0).columns.tolist()
    idcol,timecol,typecol=([header[0],header[1],header[9]] if header[0].startswith('01 - ') else ['trip_id','start_time','usertype'])
    n=0; ids=set(); typ=collections.Counter(); outside=0
    for df in pd.read_csv(z.open(member),usecols=[idcol,timecol,typecol],chunksize=250000,dtype={idcol:'int64',timecol:'string',typecol:'string'}):
     t=pd.to_datetime(df[timecol],format='mixed',errors='raise')
     assert not (t.isna().any() or df[typecol].isna().any())
     assert df[idcol].is_unique
     new=set(df[idcol]); assert ids.isdisjoint(new);ids.update(new)
     assert set(df[typecol])<= {'Customer','Subscriber'},set(df[typecol])
     outside+=int(((t.dt.year!=y)|((t.dt.month-1)//3+1!=q)).sum())
     d=t.dt.strftime('%Y-%m-%d')
     for (day,k),v in df.assign(day=d).groupby(['day',typecol]).size().items():daily[(day,k)]+=int(v)
     typ.update(df[typecol].value_counts().to_dict()); n+=len(df)
    assert outside==0,(name,outside)
   manifest.append(dict(archive=name,url=BASE+name,sha256=sha,size=f.stat().st_size,member=member,rows=n,customer=typ['Customer'],subscriber=typ['Subscriber']))
   print(name,n,dict(typ),flush=True)
 days=sorted({d for d,k in daily});assert len(days)==730,(len(days),days[:1],days[-1:])
 out=ROOT/'data'/'divvy_daily_study.csv'
 with out.open('w',newline='')as f:
  w=csv.writer(f);w.writerow(['date','customer','subscriber'])
  for d in days:w.writerow([d,daily[d,'Customer'],daily[d,'Subscriber']])
 assert sum(daily.values())==sum(a['rows'] for a in manifest)
 doc={'source':'Divvy official historical trip archives; aggregate analytical study only','archives':manifest,'days':len(days),'rows':sum(daily.values()),'daily_sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
 if expected: assert doc==expected,'Source or derived result changed'
 (ROOT/'data'/'divvy_manifest.json').write_text(json.dumps(doc,indent=2)+'\n')
 print(doc,flush=True)
if __name__=='__main__':main()
