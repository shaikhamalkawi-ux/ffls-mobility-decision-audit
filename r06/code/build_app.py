from pathlib import Path
import pandas as pd,numpy as np,json
R=Path(__file__).resolve().parents[1];O=R/'results';D=R/'docs/r06_data';D.mkdir(parents=True,exist_ok=True)
a=pd.concat([pd.read_csv(O/f'r06_{g}_intervals.csv') for g in ['energy','mobility','temporal']]);a['contract']='Aggregate'
b=pd.concat([pd.read_csv(O/'r06_labelled_intervals.csv'),pd.read_csv(O/'r06_temporal_labelled_intervals.csv')])
d=pd.concat([a,b],ignore_index=True)
index=[]
for (name,domain,contract),g in d.groupby(['case','domain','contract'],sort=False):
 # dates shared by all methods and levels, precision retained sufficiently for 1e-7 guard
 dates=sorted(g.date.unique());truth=g[(g.method==g.method.iloc[0])&(g.level==.9)].set_index('date').loc[dates].truth.tolist()
 obj={'case':name,'domain':domain,'contract':contract,'dates':dates,'truth':truth,'levels':{}}
 for (level,method),s in g.groupby(['level','method'],sort=False):
  ss=s.set_index('date').loc[dates]; assert np.allclose(ss.truth,truth)
  vals=[[round(float(v),12) if np.isfinite(v) else None for v in row] for row in ss[['center','lo','hi']].to_numpy()]
  obj['levels'].setdefault(str(level),{})[method]=vals
 fn=f'{name}_{contract}.json';(D/fn).write_text(json.dumps(obj,separators=(',',':'),allow_nan=False))
 index.append({'case':name,'domain':domain,'contract':contract,'file':fn,'n':len(dates)})
(D/'index.json').write_text(json.dumps(index,separators=(',',':')))
print(len(index),'data files',len(d),'interval records')
