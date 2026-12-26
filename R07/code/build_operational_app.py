import pandas as pd,json,math
from pathlib import Path
R=Path(__file__).resolve().parents[1];s=pd.read_csv(R/'results_r07/summary.csv',dtype={'test':str})
out=[]
for (source,target,test),p in s.groupby(['source','target','test'],sort=True):
 rows=[]
 for _,r in p.iterrows():
  a=[r.contract,float(r.level),r.method,float(r.d),r.rule,int(r.n),int(r.issued),int(r.wrong),int(r.covered),round(float(r.loss),8),round(float(r.regret),8),None if pd.isna(r.exposure_weighted_loss) else round(float(r.exposure_weighted_loss),8)]
  rows.append(a)
 out.append({'source':source,'target':target,'test':test,'rows':rows})
(R/'docs/r07_data.json').write_text(json.dumps({'version':'R07','cases':out},separators=(',',':')))
print(len(out),'cases',sum(len(c['rows']) for c in out),'rows')
