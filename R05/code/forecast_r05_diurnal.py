from forecast_r05 import *
import forecast_r04 as base
def ci28(diffs,seed):
 vals=np.array(diffs,dtype=float);n=len(vals);rng=np.random.default_rng(seed)
 starts=rng.integers(n,size=(2000,math.ceil(n/28)));idx=(starts[:,:,None]+np.arange(28))%n
 v=vals[idx.reshape(2000,-1)[:,:n]].mean(axis=1)
 return [float(vals.mean()),float(np.quantile(v,.025)),float(np.quantile(v,.975))]
def run():
 base.block_ci=ci28
 p=ROOT/'data'/'neso_gb_diurnal.csv';m0=json.loads((ROOT/'data'/'neso_gb_diurnal_manifest.json').read_text());assert digest(p)==m0['daily_sha256']
 ws=[];ex=[]
 for r in csv.DictReader(p.open()):
  c=[[int(r[a]),int(r[b])] for a,b in [('early_solar','early_wind'),('late_solar','late_wind')]]
  x=[sum(a[j] for a in c) for j in (0,1)];b=[sum(a) for a in c]
  if min(x+b)<=0:ex.append(r['date']);continue
  A=[[F(c[i][j],x[j]) for j in (0,1)] for i in (0,1)];assert mul(A,x)==b
  ws.append(dict(week=r['date'],year=int(r['date'][:4]),counts=c,x=x,b=b,A=A))
 tr=[w for w in ws if w['year'] in (2021,2022)];cal=[w for w in ws if w['year']==2023];te=[w for w in ws if w['year'] in (2024,2025,2026)]
 qa=Counter();name='GB-06UTC'
 f,radii,qs=fit_cal(name,tr,cal);diag=scale_diagnostic(f,qa)
 meta,rows,summary,match,totals,app=evaluate(name,name,tr,cal,te,f,radii,qs,qa)
 meta.update(domain='energy',mass_unit='0.5 MWh',class2='reported wind',period='day',cutoff='06:00 UTC',bootstrap_block_days=28,exploratory=True)
 app['metadata']=meta
 dd=decomposition(name,te,f,radii,qa)
 weekly=[]
 for k,ww in [('fit',tr),('cal',cal),('test',te)]:
  for w in ww:weekly.append(dict(source=name,split=k,week=w['week'],early_class1=w['counts'][0][0],early_class2=w['counts'][0][1],late_class1=w['counts'][1][0],late_class2=w['counts'][1][1]))
 # Year-specific locked test results, both decision and MAE.
 annual=[]
 for y in (2024,2025,2026):
  rr=[r for r in rows if r['week'].startswith(str(y)) and r['nominal']=='9/10' and r['threshold']=='3/4']
  methods=['FFLS calibrated total s0.10 e0.10','FFLS ridge total','Weekday profile','Direct ridge','Month prior','Previous week']
  for method in methods:
   v=[r for r in rr if r['method']==method];assert len(v)==sum(w['year']==y for w in te)
   mae=[abs(F(r['point'])-F(r['truth'])) for r in v if r['point']!='']
   annual.append(dict(year=y,method=method,n=len(v),admitted=sum(r['admitted'] for r in v),share_covered=sum(r['covered'] for r in v),issued=sum(r['decision']!='defer' for r in v),errors=sum(r['error'] for r in v),mean_width=sum(r['width'] for r in v)/len(v),mae_pp=float(100*sum(mae)/len(mae)) if mae else None))
 for k,v in [('weekly',weekly),('decisions',rows),('summary',summary),('matched',match),('totals',totals),('decomposition',dd),('decomposition_annual',annual_summary(dd,[meta],[diag])),('annual_primary',annual)]:export_csv(OUT/f'r05_diurnal_{k}.csv',v)
 for k,v in [('metadata',meta),('scale_diagnostic',{'source':name,**diag}),('qa',dict(qa,decision_rows=len(rows),decomposition_rows=len(dd),excluded_days=ex))]:(OUT/f'r05_diurnal_{k}.json').write_text(json.dumps(v,indent=2,allow_nan=False))
 file=f'forecast_{name}_to_{name}.json';(ROOT/'docs'/file).write_text(json.dumps(app,separators=(',',':'),allow_nan=False))
 old=[r for r in json.loads((ROOT/'docs'/'forecast_index.json').read_text()) if r['origin']!=name]
 (ROOT/'docs'/'forecast_index.json').write_text(json.dumps([dict(origin=name,target=name,file=file)]+old,indent=2))
 print('QA',dict(qa),'rows',len(rows),'excluded',ex)
if __name__=='__main__':run()
