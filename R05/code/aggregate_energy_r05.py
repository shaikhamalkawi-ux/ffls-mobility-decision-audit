"""Deterministic NESO study input; uses operator-published UTC data, no study imputation."""
from pathlib import Path
from datetime import datetime, date, timedelta
from decimal import Decimal
import json, csv, hashlib, collections, argparse
ROOT=Path(__file__).resolve().parents[1]
SRC='https://api.neso.energy/dataset/88313ae5-94e4-4ddc-a790-593554d8c6b9/resource/f93d1835-75bc-43e5-84ad-12472b180a98/download/df_fuel_ckan.csv'
PORTAL='https://www.neso.energy/data-portal/historic-generation-mix'
LICENCE='https://www.neso.energy/data-portal/neso-open-licence'
def hashfile(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write_csv(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run(src,selected=False):
 p=Path(src); d=ROOT/'data';d.mkdir(exist_ok=True)
 groups=collections.defaultdict(dict); audit=collections.Counter(); extract=[]
 for row in csv.DictReader(p.open()):
  audit['all_source_rows']+=1
  stamp=datetime.fromisoformat(row['DATETIME'].replace('Z','+00:00'))
  if not(2021<=stamp.year<=2025):continue
  audit['selected_rows']+=1
  day=stamp.date();slot=stamp.hour*2+stamp.minute//30
  if stamp.minute not in (0,30) or stamp.second or stamp.microsecond:raise ValueError(f'off-grid timestamp {stamp}')
  if slot in groups[day]:raise ValueError(f'duplicate timestamp {stamp}')
  vals=[Decimal(row[c]) for c in ['SOLAR','WIND','WIND_EMB']]
  if any(not v.is_finite() or v<0 or v!=v.to_integral_value() for v in vals):raise ValueError(f'invalid/noninteger MW {stamp}')
  solar,wind,emb=map(int,vals)
  groups[day][slot]=(solar,wind+emb)
  extract.append({'DATETIME':stamp.isoformat(),'SOLAR':solar,'WIND':wind,'WIND_EMB':emb})
 first=date(2021,1,1);last=date(2025,12,31);expected=(last-first).days+1
 daily=[];missing=[]
 for i in range(expected):
  day=first+timedelta(days=i); rows=groups[day]
  if set(rows)!=set(range(48)):
   missing.append(str(day));continue
  daily.append({'date':str(day),'solar_ticks':sum(v[0] for v in rows.values()),'wind_ticks':sum(v[1] for v in rows.values())})
 assert len(extract)==sum(map(len,groups.values()))
 out=d/'neso_gb_daily_2021_2025.csv';write_csv(out,daily)
 ext=ROOT/'energy'/'neso_gb_selected_slots_2021_2025.csv';ext.parent.mkdir(exist_ok=True);write_csv(ext,extract)
 sums={k:sum(row[k] for row in daily) for k in ('solar_ticks','wind_ticks')}
 manifest=dict(provider='National Energy System Operator',source_page=PORTAL,source_csv=SRC,licence=LICENCE,attribution='Supported by National Energy SO Open Data',retrieval_date='2026-12-25',source_file=p.name,source_bytes=p.stat().st_size,source_sha256=hashfile(p),source_kind='selected reproducible snapshot' if selected else 'original provider CSV snapshot',source_rows=audit['all_source_rows'],selected_rows=audit['selected_rows'],expected_days=expected,complete_days=len(daily),excluded_days=missing,timezone='UTC as provider data dictionary',interval_minutes=30,representation='each tick = 0.5 MWh, sum of integer MW values at 30min; WIND + WIND_EMB, SOLAR as published',definitions='Reported wind includes WIND and WIND_EMB; reported SOLAR excludes any transmission-connected solar in OTHER. Provider historic data may be seasonally corrected; no study-side imputation.',daily_sha256=hashfile(out),selected_slots_sha256=hashfile(ext),**sums)
 (d/'neso_gb_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print(json.dumps(manifest,indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('csv');ap.add_argument('--selected',action='store_true');a=ap.parse_args();run(a.csv,a.selected)
