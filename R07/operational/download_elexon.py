import concurrent.futures as cf,datetime as dt,gzip,hashlib,json,pathlib,time,urllib.request
BASE='https://data.elexon.co.uk/bmrs/api/v1'
ROOT=pathlib.Path(__file__).parent
RAW=ROOT/'raw'; RAW.mkdir(exist_ok=True)
D0=dt.date(2024,1,1); D1=dt.date(2026,4,1)
days=[D0+dt.timedelta(days=k) for k in range((D1-D0).days)]
jobs=[(f'Elexon_DISEBSP_{d}.json.gz',BASE+f'/balancing/settlement/system-prices/{d}?format=json') for d in days]
for y in (2024,2025,2026):
 for m in range(1,13 if y<2026 else 4):
  s=dt.date(y,m,1); e=dt.date(y+(m==12),m%12+1,1)
  jobs.append((f'Elexon_MID_{y}-{m:02d}.json.gz',BASE+f'/datasets/MID/stream?from={s}T00:00Z&to={e}T00:00Z'))
def get(j):
 name,url=j; p=RAW/name
 for i in range(3):
  try:
   if p.exists():
    with gzip.open(p,'rb') as f:b=f.read()
   else:
    with urllib.request.urlopen(url,timeout=35) as f:b=f.read()
    d=json.loads(b);assert isinstance(d,list) or isinstance(d.get('data'),list)
    with gzip.open(p,'wb') as f:f.write(b)
   return {'file':name,'url':url,'raw_bytes':len(b),'sha256_original':hashlib.sha256(b).hexdigest()}
  except Exception as e:
   if p.exists():p.unlink()
   err=repr(e);time.sleep(i*2+1)
 return {'file':name,'url':url,'error':err}
# Prioritize MID and earliest year. bounded concurrency; no user credentials.
jobs=jobs[-27:]+jobs[:-27]
with cf.ThreadPoolExecutor(max_workers=9) as ex:
 out=[]
 for i,r in enumerate(ex.map(get,jobs),1):
  out.append(r)
  if i%50==0 or 'error' in r:
   print(i,'/',len(jobs),'errors',sum('error' in x for x in out),flush=True)
(ROOT/'r07_elexon_full_manifest.json').write_text(json.dumps(out,indent=2))
