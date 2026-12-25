"""Exact sequential-read finalization of native monthly private ID/day keys; avoids strided mmap."""
import argparse,json,hashlib,re
from pathlib import Path
from datetime import date,timedelta
from zipfile import ZipFile
import numpy as np,pandas as pd
from collections import Counter
from aggregate_nyc import sha256,ROOT
p=argparse.ArgumentParser();p.add_argument('private_folder',type=Path);p.add_argument('output',type=Path);a=p.parse_args();F=a.private_folder.resolve();O=a.output.resolve();O.mkdir(parents=True,exist_ok=True)
D=np.dtype([('id','<u8'),('code','<u2')]);all_unique=[]
for y in (2022,2023):
 print('start sequential finalization',y,flush=True)
 files=[];counts=np.zeros(732,dtype=np.int64);bad=Counter();raw=0;n=0
 with ZipFile(F/f'{y}.zip')as z:
  ignored=[s for s in z.namelist()if not s.endswith('/') and ('__MACOSX'in s or not s.lower().endswith('.zip') or re.search(r'(^|[/_\-])JC[-_ ]|jersey',s,re.I))]
  valid_entries={int(re.search(rf'{y}(\d\d)-citibike-tripdata\.zip$',s)[1]):s for s in z.namelist()if s.endswith('.zip')and s not in ignored}
 assert set(valid_entries)==set(range(1,13))
 sizes=[(F/f'{y}{m:02}.keys').stat().st_size//10 for m in range(1,13)]
 N=sum(sizes);ids=np.empty(N,dtype=np.uint64);codes=np.empty(N,dtype=np.uint16);offset=0
 for mo,size in enumerate(sizes,1):
  arr=np.fromfile(F/f'{y}{mo:02}.keys',dtype=D);assert len(arr)==size
  ids[offset:offset+size]=arr['id'];codes[offset:offset+size]=arr['code'];offset+=size
  counts+=np.bincount(arr['code'],minlength=732);del arr
  nb=0
  for line in (F/f'{y}{mo:02}.tsv').read_text().splitlines():
   s=line.split('\t');entry=valid_entries[mo]
   if s[0]=='IGNORE':ignored.append(entry+'!'+s[1]);continue
   name,r,kept,bi,bc,bd,mn,mx,off,crc,sz,header=s;ex={'invalid_id':int(bi),'invalid_class':int(bc),'invalid_start_or_year':int(bd)};bad.update(ex);raw+=int(r);nb+=int(kept)
   assert int(r)==int(kept)+sum(ex.values())
   files.append(dict(member=entry+'!'+name,rows=int(r),kept_before_dedup=int(kept),excluded=ex,start=mn,end=mx,expected_file_month=f'{y}-{mo:02d}',outside_named_month=int(off),columns=header.split('|'),crc32=crc,uncompressed_bytes=int(sz)))
  assert nb==size
 print('read all keys',y,N,flush=True)
 order=np.argsort(ids,kind='quicksort');i=ids[order];c=codes[order];del ids,codes,order
 print('sorted',y,flush=True)
 same=i[1:]==i[:-1];eq=np.flatnonzero(same);removed=0;conflict=0
 if len(eq):
  for block in np.split(eq,np.flatnonzero(np.diff(eq)>1)+1):
   rr=np.arange(block[0],block[-1]+2);vals=c[rr];consistent=np.all(vals==vals[0])
   for v in vals[1:]if consistent else vals:counts[int(v)]-=1;removed+=1
   if not consistent:conflict+=len(vals)
 assert raw==int(counts.sum())+sum(bad.values())+removed
 uniq=i[np.r_[True,~same]];del i,c,same,eq
 # Exact private sorted IDs, conservative inclusion of conflicting IDs.
 np.save(O/f'{y}_ids_sorted.npy',uniq);all_unique.append(len(uniq));del uniq
 print('grouped',y,'removed',removed,'conflicts',conflict,flush=True)
 nd=(date(y+1,1,1)-date(y,1,1)).days;days=[dict(date=str(date(y,1,1)+timedelta(days=d)),customer=int(counts[2*d]),subscriber=int(counts[2*d+1]))for d in range(nd)if counts[2*d]+counts[2*d+1]]
 out=O/f'nyc_{y}_daily.csv';pd.DataFrame(days).to_csv(out,index=False)
 archive=F/f'{y}.zip';digest=sha256(archive)
 res=dict(year=y,url=f'https://s3.amazonaws.com/tripdata/{y}-citibike-tripdata.zip',sha256=digest,bytes=archive.stat().st_size,raw_rows=raw,retained=int(counts.sum()),exclusions=dict(bad),duplicate_removed=removed,conflicting_duplicate_rows=conflict,observed_days=len(days),missing_dates=[str(date(y,1,1)+timedelta(days=d))for d in range(nd)if not counts[2*d]+counts[2*d+1]],ignored_members=ignored,files=files,daily_sha256=sha256(out),engine='stored-inner ZIP streaming C++ CSV, outer unzip + every inner CRC/central directory; sequential binary read exact ID sort')
 (O/f'nyc_{y}_manifest.json').write_text(json.dumps(res,indent=2)+'\n')
 print('YEAR',y,'raw',raw,'retained',int(counts.sum()),'removed',removed,'days',len(days),'bad',dict(bad),flush=True)
# Exact intersection in chunks via vectorized searches against sorted IDs. Memory bounded.
x=np.load(O/'2022_ids_sorted.npy');z=np.load(O/'2023_ids_sorted.npy')
cnt=0
for i in range(0,len(x),500000):
 k=x[i:i+500000];j=np.searchsorted(z,k);good=j<len(z);cnt+=int((z[j[good]]==k[good]).sum())
cross=dict(annual_unique_ids={str(y):v for y,v in zip((2022,2023),all_unique)},cross_year_intersection=cnt)
(O/'nyc_cross_year_id_check.json').write_text(json.dumps(cross,indent=2))
print(cross,flush=True)
assert cnt==0
