"""Obtain official archives via their recorded URLs; no raw redistribution."""
from pathlib import Path
import subprocess, json, concurrent.futures, argparse
ROOT=Path(__file__).resolve().parents[1]
def run(dest):
 dest.mkdir(parents=True,exist_ok=True)
 urls=json.loads((ROOT/'data/archive_urls.json').read_text())
 def fetch(kv):
  k,u=kv;p=dest/(k+'.zip')
  if not p.exists():
   tmp=p.with_suffix('.part')
   subprocess.run(["curl","-fLsS","--retry","2","--max-time","90",u,"-o",str(tmp)],check=True);tmp.rename(p)
  print(k,p.stat().st_size,flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:list(e.map(fetch,sorted(urls.items())))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=Path);run(p.parse_args().dest)
