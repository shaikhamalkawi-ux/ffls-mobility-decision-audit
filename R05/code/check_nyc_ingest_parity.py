"""Compare independent Arrow intake logs against final native manifests, all overlapping CSVs."""
from pathlib import Path
import re,json
R=Path(__file__).resolve().parents[1];details=[]
for y in (2022,2023):
 m=json.loads((R/'data'/f'nyc_{y}_manifest.json').read_text())
 rows={r['member'].split('!')[-1]:r for r in m['files']}
 for line in (R/'results'/f'nyc_ingest_{y}.log').read_text().splitlines():
  x=re.match(r"\d+ .+!([^ ]+) (\d+) (\d+) \{'invalid_id': (\d+), 'invalid_class': (\d+), 'invalid_start_or_year': (\d+)\} (\S+) (\S+) outside file month (\d+)",line)
  if not x:continue
  r=rows[x[1]];s=[str(r['rows']),str(r['kept_before_dedup']),*(str(r['excluded'][k])for k in ['invalid_id','invalid_class','invalid_start_or_year']),r['start'],r['end'],str(r['outside_named_month'])]
  assert list(x.groups()[1:])==s,(x.groups(),s)
  details.append(dict(year=y,file=x[1],rows=r['rows']))
res=dict(csv_files=len(details),raw_rows=sum(r['rows']for r in details),matching_fields_per_file=8,files=details)
(R/'results'/'nyc_ingest_parity.json').write_text(json.dumps(res,indent=2))
print(res)
