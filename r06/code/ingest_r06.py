"""Official CSV -> 24 hourly MWh by class; no fill or interpolation."""
from pathlib import Path
import pandas as pd, numpy as np, hashlib, json, sys, gzip
ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'data_r06'
start=pd.Timestamp('2021-01-01',tz='UTC'); end=pd.Timestamp('2026-01-01',tz='UTC')
files={'GB':Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'R05/energy/raw/neso_generation.csv','FR': D/'raw/rte_france.csv'}
cols=['solar','wind','gas']; report={}
for name,fp in files.items():
 if name=='GB':
  a=pd.read_csv(fp,usecols=['DATETIME','GAS','WIND','WIND_EMB','SOLAR'])
  ts=pd.to_datetime(a.DATETIME,utc=True,format='mixed',errors='coerce'); x=pd.DataFrame({'time':ts,'solar':pd.to_numeric(a.SOLAR,errors='coerce'),'wind':pd.to_numeric(a.WIND,errors='coerce')+pd.to_numeric(a.WIND_EMB,errors='coerce'),'gas':pd.to_numeric(a.GAS,errors='coerce')})
 else:
  a=pd.read_csv(fp); ts=pd.to_datetime(a.date_heure,utc=True,format='mixed',errors='coerce')
  x=pd.DataFrame({'time':ts,'solar':pd.to_numeric(a.solaire,errors='coerce'),'wind':pd.to_numeric(a.eolien,errors='coerce'),'gas':pd.to_numeric(a.gaz,errors='coerce')})
 x=x[(x.time>=start)&(x.time<end)].copy()
 structural_placeholders=0
 if name=='FR':
  off=x.time.dt.minute.isin([15,45]); assert x.loc[off,cols].isna().all().all()
  structural_placeholders=int(off.sum()); x=x.loc[~off].copy()
 x['date']=x.time.dt.floor('D'); x=x.sort_values('time')
 rows=[]; exclusions=[]; frequencies={}; valid_slots=0
 groups=dict(tuple(x.groupby('date')))
 for day in pd.date_range(start,end-pd.Timedelta(days=1),freq='D'):
  g=groups.get(day)
  if g is None: exclusions.append([str(day.date()),'no rows',0]);continue
  n=len(g); v=g[cols].to_numpy(float); freq=1440//n if n and 1440%n==0 else 0
  valid_freq = freq in (15,30,60)
  expected=pd.date_range(day,periods=n,freq=f'{freq}min') if valid_freq else None
  if not valid_freq or not g.time.reset_index(drop=True).equals(pd.Series(expected)):
   exclusions.append([str(day.date()),'not complete unique regular UTC slots',n]);continue
  if not np.isfinite(v).all() or (v<0).any(): exclusions.append([str(day.date()),'missing or negative selected MW',n]);continue
  if (v.sum(0)<=0).any(): exclusions.append([str(day.date()),'nonpositive class daily mass',n]);continue
  # MW times interval length in hours; exact (quarter/half MWh integers for integer MW)
  hourly=(v.reshape(24,n//24,3).sum(1)*freq/60)
  assert np.allclose(hourly.sum(0),v.sum(0)*freq/60)
  # Independent grouping parity: group by hour with separate pandas aggregation
  py=g.assign(hour=g.time.dt.hour).groupby('hour')[cols].sum().to_numpy()*freq/60
  assert np.allclose(hourly,py,atol=1e-8)
  rows.extend([[str(day.date()),h,*row] for h,row in enumerate(hourly)])
  frequencies[str(freq)]=frequencies.get(str(freq),0)+1;valid_slots+=n
 o=pd.DataFrame(rows,columns=['date','hour']+cols)
 o.to_csv(D/f'{name}_hourly.csv',index=False)
 pd.DataFrame(exclusions,columns=['date','reason','rows']).to_csv(D/f'{name}_day_exclusions.csv',index=False)
 yr=o.groupby(o.date.str[:4]).date.nunique().to_dict()
 report[name]={'source':str(fp.name),'source_bytes':fp.stat().st_size,'source_sha256':hashlib.file_digest(open(fp,'rb'),'sha256').hexdigest(),'rows_in_window':len(x),'structural_quarter_hour_placeholders':structural_placeholders,'raw_rows':len(a),'unparseable_timestamps_all_source':int(ts.isna().sum()),'eligible_days':int(o.date.nunique()),'eligible_source_slots':valid_slots,'frequency_minutes_day_counts':frequencies,'year_eligible_days':yr,'excluded_days':len(exclusions),'hourly_rows':len(o),'hourly_sha256':hashlib.file_digest(open(D/f'{name}_hourly.csv','rb'),'sha256').hexdigest(),'column_target':['solar','wind','gas'],'source_url':(D/'source_url.txt').read_text().strip() if name=='FR' else 'https://www.neso.energy/data-portal/historic-generation-mix/historic_gb_generation_mix'}
 print(name,json.dumps(report[name]),flush=True)
(ROOT/'results/r06_intake.json').write_text(json.dumps(report,indent=2)+'\n')
