"""Faster, CRC-checked streaming audit of official nested NYC ZIPs. Private keys never distributed."""
import argparse, concurrent.futures as cf, hashlib, json, re, subprocess, sys, os, time
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
from datetime import date,timedelta
import numpy as np,pandas as pd
from aggregate_nyc import sha256,ROOT
URL='https://s3.amazonaws.com/tripdata/'
def month_job(args):
 y,mo,outer,entry,folder,exe=args
 k=folder/f'{y}{mo:02d}.keys';log=k.with_suffix('.tsv');tmp=k.with_suffix('.keys.tmp')
 if k.exists()and log.exists():return y,mo,str(k),str(log),entry
 with log.with_suffix('.tsv.tmp').open('w') as out:
  p=subprocess.Popen(['unzip','-p',str(outer),entry],stdout=subprocess.PIPE)
  q=subprocess.run([str(exe),str(y),str(mo),str(tmp)],stdin=p.stdout,stdout=out,stderr=subprocess.PIPE,text=True)
  p.stdout.close();rc=p.wait()
 if rc or q.returncode:raise RuntimeError((entry,rc,q.returncode,q.stderr))
 tmp.rename(k);log.with_suffix('.tsv.tmp').rename(log)
 print('MONTH',y,mo,k.stat().st_size//10,'valid before dedup',flush=True)
 return y,mo,str(k),str(log),entry
def run(folder,workers):
 exe=folder/'nyc_stream'
 subprocess.run(['g++','-O3','-std=c++17',str(ROOT/'code/nyc_stream.cpp'),'-lz','-o',str(exe)],check=True)
 jobs=[];ignored={};archives={}
 for y in (2022,2023):
  a=folder/f'{y}.zip';archives[y]=a
  if not a.exists():subprocess.run(['curl','-fLsS','--retry','2',URL+f'{y}-citibike-tripdata.zip','-o',str(a)],check=True)
  with ZipFile(a)as z:
   ignored[y]=[s for s in z.namelist()if not s.endswith('/') and ('__MACOSX'in s or not s.lower().endswith('.zip') or re.search(r'(^|[/_\-])JC[-_ ]|jersey',s,re.I))]
   for n in z.namelist():
    if n.endswith('/') or n in ignored[y]:continue
    m=re.search(rf'{y}(0[1-9]|1[0-2])-citibike-tripdata\.zip$',n)
    assert m,n;jobs.append((y,int(m.group(1)),a,n,folder,exe))
 assert len(jobs)==24 and {j[:2]for j in jobs}=={(y,m)for y in (2022,2023)for m in range(1,13)}
 results=[]
 with cf.ThreadPoolExecutor(max_workers=workers)as pool:
  for f in cf.as_completed([pool.submit(month_job,j)for j in jobs]):results.append(f.result())
 for y in (2022,2023):
  print('FINALIZING',y,flush=True);rs=sorted(r for r in results if r[0]==y);manifest=[];bad=Counter();raw=0
  keys=[];counts=np.zeros(732,dtype=np.int64)
  for _,mo,k,log,entry in rs:
   ar=np.memmap(k,dtype=np.dtype([('id','<u8'),('code','<u2')]),mode='r');keys.append(ar)
   counts+=np.bincount(ar['code'],minlength=732);nb=0
   for line in Path(log).read_text().splitlines():
    s=line.split('\t')
    if s[0]=='IGNORE':ignored[y].append(entry+'!'+s[1]);continue
    n,r,kept,bi,bc,bd,mn,mx,off,crc,sz,header=s
    ex={'invalid_id':int(bi),'invalid_class':int(bc),'invalid_start_or_year':int(bd)};bad.update(ex);raw+=int(r);nb+=int(kept)
    assert int(r)==int(kept)+sum(ex.values())
    manifest.append(dict(member=entry+'!'+n,rows=int(r),kept_before_dedup=int(kept),excluded=ex,start=mn,end=mx,expected_file_month=f'{y}-{mo:02d}',outside_named_month=int(off),columns=header.split('|'),crc32=crc,uncompressed_bytes=int(sz)))
   assert nb==len(ar)
  # Compact arrays, sorting by exact full ID, then remove consistent duplicates or conflicting groups.
  ids=np.concatenate([ar['id']for ar in keys]);codes=np.concatenate([ar['code']for ar in keys]);del keys
  sort=np.argsort(ids,kind='stable');i=ids[sort];c=codes[sort];del ids,codes,sort
  eq=np.flatnonzero(i[1:]==i[:-1]);removed=0;conflict=0
  if len(eq):
   blocks=np.split(eq,np.where(np.diff(eq)>1)[0]+1)
   for block in blocks:
    rr=np.arange(block[0],block[-1]+2);vals=c[rr];consistent=np.all(vals==vals[0])
    for v in vals[1:]if consistent else vals:counts[int(v)]-=1;removed+=1
    if not consistent:conflict+=len(vals)
  assert raw==int(counts.sum())+sum(bad.values())+removed
  # Keep full identifiers only in private staging for cross-year exact intersection.
  np.save(folder/f'{y}_ids_sorted.npy',np.unique(i));del i,c
  nd=(date(y+1,1,1)-date(y,1,1)).days
  days=[dict(date=str(date(y,1,1)+timedelta(days=d)),customer=int(counts[2*d]),subscriber=int(counts[2*d+1]))for d in range(nd)if counts[2*d]+counts[2*d+1]]
  out=ROOT/'data'/f'nyc_{y}_daily.csv';pd.DataFrame(days).to_csv(out,index=False)
  result=dict(year=y,url=URL+f'{y}-citibike-tripdata.zip',sha256=sha256(archives[y]),bytes=archives[y].stat().st_size,raw_rows=raw,retained=int(counts.sum()),exclusions=dict(bad),duplicate_removed=removed,conflicting_duplicate_rows=conflict,observed_days=len(days),missing_dates=[str(date(y,1,1)+timedelta(days=d))for d in range(nd)if not counts[2*d]+counts[2*d+1]],ignored_members=ignored[y],files=manifest,daily_sha256=sha256(out),engine='stored-inner ZIP streaming C++ CSV, outer unzip + every inner CRC/central directory')
  (ROOT/'data'/f'nyc_{y}_manifest.json').write_text(json.dumps(result,indent=2)+'\n')
  print('YEAR',y,'raw',raw,'retained',int(counts.sum()),'duplicate_removed',removed,'bad',dict(bad),'days',len(days),flush=True)
 a,b=[np.load(folder/f'{y}_ids_sorted.npy',mmap_mode='r')for y in (2022,2023)]
 both=np.intersect1d(a,b,assume_unique=True)
 cross=dict(annual_unique_ids={str(y):len(v)for y,v in zip((2022,2023),(a,b))},cross_year_intersection=len(both))
 (ROOT/'data'/'nyc_cross_year_id_check.json').write_text(json.dumps(cross,indent=2));print(cross,flush=True)
 if len(both):raise ValueError('Cross-year overlap: investigate before forecast')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--workers',type=int,default=4);a=p.parse_args();run(a.folder.resolve(),a.workers)
