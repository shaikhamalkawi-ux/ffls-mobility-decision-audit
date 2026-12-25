from pathlib import Path
import pandas as pd,numpy as np,json,sys,hashlib
R=Path(__file__).resolve().parents[1];p=Path(sys.argv[1]) if len(sys.argv)>1 else R.parent/'R05/energy/raw/neso_generation.csv'
a=pd.read_csv(p,usecols=['DATETIME','GAS','WIND','WIND_EMB','SOLAR']);t=pd.to_datetime(a.DATETIME,format='mixed',utc=True)
a=pd.DataFrame({'t':t,'solar':a.SOLAR,'wind':a.WIND+a.WIND_EMB,'gas':a.GAS});a=a[(a.t>='2026-01-01')&(a.t<'2026-12-25')].sort_values('t');a['date']=a.t.dt.floor('D')
out=[]
for d,g in a.groupby('date'):
 assert len(g)==48 and list(g.t)==list(pd.date_range(d,periods=48,freq='30min'))
 v=g[['solar','wind','gas']].to_numpy(float);assert np.isfinite(v).all() and (v>=0).all() and (v.sum(0)>0).all()
 h=v.reshape(24,2,3).sum(1)/2;assert np.allclose(h,g.assign(hr=g.t.dt.hour).groupby('hr')[['solar','wind','gas']].sum().to_numpy()/2)
 out.extend([[str(d.date()),i,*x] for i,x in enumerate(h)])
f=pd.DataFrame(out,columns=['date','hour','solar','wind','gas']);assert f.date.nunique()==358;f.to_csv(R/'data_r06/GB_2026_hourly.csv',index=False)
(R/'results/r06_gb2026_intake.json').write_text(json.dumps({'eligible_days':f.date.nunique(),'eligible_source_slots':len(a),'source_sha256':hashlib.file_digest(open(p,'rb'),'sha256').hexdigest(),'hourly_sha256':hashlib.file_digest(open(R/'data_r06/GB_2026_hourly.csv','rb'),'sha256').hexdigest()},indent=2))
