import gzip,hashlib,json,pathlib,zipfile
R=pathlib.Path(__file__).resolve().parents[1];P=R/'operational'
def h(b):return hashlib.sha256(b).hexdigest()
audit={'initial_archive_files':0,'elexon_full_responses':0,'r06_unchanged_results':0,'r06_unchanged_inputs':0}
for line in (P/'SHA256SUMS.txt').read_text().splitlines():
 digest,name=line.split(maxsplit=1);assert h((P/name).read_bytes())==digest,name;audit['initial_archive_files']+=1
manifest=json.load(open(P/'r07_elexon_full_manifest.json'))
for row in manifest:
 assert 'error' not in row,row
 with gzip.open(P/'raw'/row['file'],'rb') as f:b=f.read()
 assert len(b)==row['raw_bytes'] and h(b)==row['sha256_original'],row['file']
 audit['elexon_full_responses']+=1
# Exact R06 results and data from recovered baseline; no refits, no replacement.
zpath=R.parent/'R06.zip'
if zpath.exists():
 assert h(zpath.read_bytes())=='72ac6ddd37ca9cff205424c44dbaa9eaf7ca719183c5158ec4102af49fc769a3'
 with zipfile.ZipFile(zpath) as z:
  for n in z.namelist():
   if n.startswith('R06/results/') or n.startswith('R06/data_r06/'):
    if n.endswith('/'):continue
    rel=n[4:];p=R/rel;assert p.exists() and h(p.read_bytes())==h(z.read(n)),rel
    audit['r06_unchanged_results' if rel.startswith('results/') else 'r06_unchanged_inputs']+=1
(R/'results_r07/source_checks.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
