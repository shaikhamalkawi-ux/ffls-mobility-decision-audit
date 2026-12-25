"""Citi Bike operator NYC annual ZIPs, recursive archive member audit; aggregate local day & class."""
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
from datetime import date
import argparse,json,hashlib,shutil,tempfile,re,subprocess, numpy as np, pandas as pd
import pyarrow as pa, pyarrow.csv as pacsv, pyarrow.compute as pc
ROOT=Path(__file__).resolve().parents[1]
BASE='https://s3.amazonaws.com/tripdata/'
def sha256(path):
 h=hashlib.sha256()
 with open(path,'rb')as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def run(year,folder):
 archive=folder/f'{year}.zip';url=BASE+f'{year}-citibike-tripdata.zip'
 if not archive.exists():subprocess.run(['curl','-fLsS','--retry','2',url,'-o',str(archive)],check=True)
 manifest=[];counts=Counter();bad=Counter();all_ids=[];all_codes=[];ignored=[];raw=0
 def parse(z,n,lineage):
  nonlocal raw
  with z.open(n)as file:
   first=pd.read_csv(file,nrows=0)
  norm={str(c).strip().lower().replace(' ','_'):c for c in first.columns}
  # Modern provider schema. Old user-type schema is explicitly rejected rather than silently mapped.
  assert set(['ride_id','started_at','member_casual'])<=norm.keys(),(lineage,list(first.columns))
  cols=[norm[k] for k in ['ride_id','started_at','member_casual']]
  cnt=Counter();nr=0;ex=Counter();min_date=None;max_date=None
  from datetime import timedelta
  month=re.search(r'(20\d{2})(0[1-9]|1[0-2])',lineage.split('!')[-1])
  expected=month.group(1)+'-'+month.group(2) if month else None
  outside_named_month=0
  nd=(date(year+1,1,1)-date(year,1,1)).days
  valid_dates=pa.array([str(date(year,1,1)+timedelta(days=d)) for d in range(nd)])
  with z.open(n)as file:
   reader=pacsv.open_csv(file,read_options=pacsv.ReadOptions(block_size=16*1024*1024,use_threads=False),
      convert_options=pacsv.ConvertOptions(include_columns=cols,column_types={c:pa.string() for c in cols},strings_can_be_null=False))
   for d in reader:
    nr+=len(d)
    ids=pc.utf8_trim_whitespace(d.column(0));start=pc.utf8_trim_whitespace(d.column(1));cls=pc.utf8_lower(pc.utf8_trim_whitespace(d.column(2)))
    idok=pc.match_substring_regex(ids,r'^[0-9A-Fa-f]{16}$').to_numpy(zero_copy_only=False)
    clok=pc.is_in(cls,value_set=pa.array(['member','casual'])).to_numpy(zero_copy_only=False)
    day=pc.utf8_slice_codeunits(start,0,10)
    day_index=pc.fill_null(pc.index_in(day,value_set=valid_dates),-1).to_numpy()
    dtok=pc.match_substring_regex(start,r'^\d{4}-\d{2}-\d{2}[ T](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?$').to_numpy(zero_copy_only=False)
    dateok=(day_index>=0)&dtok
    ex['invalid_id']+=int((~idok).sum());ex['invalid_class']+=int((idok&~clok).sum());ex['invalid_start_or_year']+=int((idok&clok&~dateok).sum())
    valid=idok&clok&dateok
    iv=pc.filter(ids,pa.array(valid))
    idvalues=np.fromiter((int(x.as_py(),16)for x in iv),dtype=np.uint64,count=len(iv));all_ids.append(idvalues)
    code=(day_index[valid]*2+pc.equal(cls,'member').to_numpy(zero_copy_only=False)[valid]).astype(np.int16)
    all_codes.append(code)
    for c,num in zip(*np.unique(code,return_counts=True)):cnt[int(c)]+=int(num)
    if len(code):
     mn,mx=valid_dates[int(code.min()//2)].as_py(),valid_dates[int(code.max()//2)].as_py()
     min_date=min(min_date,mn)if min_date else mn;max_date=max(max_date,mx)if max_date else mx
     if expected:
      outside_named_month+=int(pc.sum(pc.invert(pc.starts_with(pc.filter(day,pa.array(valid)),expected))).as_py())
  raw+=nr;counts.update(cnt);bad.update(ex)
  manifest.append(dict(member=lineage,rows=nr,kept_before_dedup=sum(cnt.values()),excluded=dict(ex),start=min_date,end=max_date,expected_file_month=expected,outside_named_month=outside_named_month,columns=list(first.columns),crc32=f'{z.getinfo(n).CRC:08x}',uncompressed_bytes=z.getinfo(n).file_size))
  print(year,lineage,nr,sum(cnt.values()),dict(ex),min_date,max_date,'outside file month',outside_named_month,flush=True)
 def visit(z,prefix=''):
  for n in z.namelist():
   if n.endswith('/') or '__MACOSX' in n or Path(n).name.startswith('.'):continue
   lineage=prefix+n
   if re.search(r'(^|[/_\-])JC[-_ ]|jersey',lineage,re.I):ignored.append(lineage);continue
   if n.lower().endswith('.csv'):parse(z,n,lineage)
   elif n.lower().endswith('.zip'):
    with tempfile.NamedTemporaryFile(suffix='.zip',dir=folder)as t:
     with z.open(n)as f:shutil.copyfileobj(f,t)
     t.flush()
     with ZipFile(t.name)as sub:visit(sub,lineage+'!')
   else:ignored.append(lineage)
 with ZipFile(archive)as z:visit(z)
 assert manifest and all_ids
 ids=np.concatenate(all_ids);codes=np.concatenate(all_codes);del all_ids,all_codes
 sort=np.argsort(ids,kind='stable');i=ids[sort];c=codes[sort];del ids,codes,sort
 eq=np.flatnonzero(i[1:]==i[:-1]);removed=0;conflict=0
 if len(eq):
  blocks=np.split(eq,np.where(np.diff(eq)>1)[0]+1)
  for block in blocks:
   rr=np.arange(block[0],block[-1]+2);vals=c[rr];consistent=np.all(vals==vals[0])
   for v in vals[1:] if consistent else vals:counts[int(v)]-=1;removed+=1
   if not consistent:conflict+=len(vals)
 assert raw==sum(counts.values())+sum(bad.values())+removed
 # Save ID keys locally only, not in the study/repo. Used for cross-year exact intersection.
 np.save(folder/f'{year}_ids_sorted.npy',np.unique(i))
 from datetime import timedelta
 nd=(date(year+1,1,1)-date(year,1,1)).days
 # Missing date is omitted (not zero filled); a single missing class on an observed date is zero by aggregation.
 days=[]
 for d in range(nd):
  short,long=counts[2*d],counts[2*d+1]
  if short+long:days.append(dict(date=str(date(year,1,1)+timedelta(days=d)),customer=short,subscriber=long))
 out=ROOT/'data'/f'nyc_{year}_daily.csv';pd.DataFrame(days).to_csv(out,index=False)
 result=dict(year=year,url=url,sha256=sha256(archive),bytes=archive.stat().st_size,raw_rows=raw,retained=sum(counts.values()),exclusions=dict(bad),duplicate_removed=removed,conflicting_duplicate_rows=conflict,observed_days=len(days),missing_dates=[str(date(year,1,1)+timedelta(days=d))for d in range(nd)if not counts[2*d]+counts[2*d+1]],ignored_members=ignored,files=manifest,daily_sha256=sha256(out))
 (ROOT/'data'/f'nyc_{year}_manifest.json').write_text(json.dumps(result,indent=2)+'\n')
 print('YEAR',year,'raw',raw,'retained',sum(counts.values()),'removed',removed,'days',len(days),'bad',dict(bad),flush=True)
def _date_ok(s,year):
 try:return date.fromisoformat(s).year==year
 except ValueError:return False
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('year',type=int);p.add_argument('folder',type=Path);a=p.parse_args();run(a.year,a.folder)
