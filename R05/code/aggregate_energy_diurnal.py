from aggregate_energy_r05 import *
def run(src):
 p=Path(src);g=collections.defaultdict(dict);n=0;extract=[]
 first=date(2021,1,1);last=date(2026,12,24)
 for r in csv.DictReader(p.open()):
  t=datetime.fromisoformat(r['DATETIME'].replace('Z','+00:00'))
  if not first<=t.date()<=last:continue
  if t.minute not in (0,30) or t.second or t.microsecond:raise ValueError('off-grid timestamp')
  dd=t.date();slot=t.hour*2+t.minute//30
  if slot in g[dd]:raise ValueError('duplicate')
  z=[Decimal(r[c]) for c in ['SOLAR','WIND','WIND_EMB']]
  assert all(a.is_finite() and a>=0 and a==a.to_integral_value() for a in z)
  solar,wind,emb=map(int,z);g[dd][slot]=(solar,wind+emb);n+=1
  extract.append(dict(DATETIME=t.isoformat(),SOLAR=solar,WIND=wind,WIND_EMB=emb))
 rr=[];bad=[]
 for i in range((last-first).days+1):
  d=first+timedelta(days=i);v=g[d]
  if set(v)!=set(range(48)):bad.append(str(d));continue
  c=[[sum(z[j] for k,z in v.items() if (k<12)==early) for j in (0,1)] for early in (True,False)]
  rr.append(dict(date=str(d),early_solar=c[0][0],early_wind=c[0][1],late_solar=c[1][0],late_wind=c[1][1]))
 out=ROOT/'data'/'neso_gb_diurnal.csv';write_csv(out,rr)
 ext=ROOT/'energy'/'neso_gb_selected_slots_2021_2026.csv';write_csv(ext,extract)
 m=dict(source_sha256=hashfile(p),extract_sha256=hashfile(ext),daily_sha256=hashfile(out),first=str(first),last=str(last),selected_rows=n,complete_days=len(rr),excluded_days=bad,units='ticks of 0.5 MWh; early 00:00-05:30 UTC incl.',attribution='Supported by National Energy SO Open Data',source_page=PORTAL,source_csv=SRC,licence=LICENCE)
 (ROOT/'data'/'neso_gb_diurnal_manifest.json').write_text(json.dumps(m,indent=2));print(m)
if __name__=='__main__':
 import sys;run(sys.argv[1])
