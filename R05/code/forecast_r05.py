"""Cross-domain replication using unchanged R04 arithmetic and locked protocol."""
from forecast_r04 import *
from pathlib import Path
def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def weeks_from_daily(rows):
 group=defaultdict(list);excluded=[]
 for d,a,b in rows:group[d-timedelta(days=d.weekday())].append((d,a,b))
 result=[]
 for w,rs in sorted(group.items()):
  if len(rs)!=7 or len({r[0] for r in rs})!=7 or w.year!=(w+timedelta(days=6)).year or any(r[1]+r[2]<=0 for r in rs):
   excluded.append(dict(week=str(w),days=len(rs),reason='incomplete/cross-year/zero total day'));continue
  c=[[sum(r[j] for r in rs if (r[0].weekday()<5)==v) for j in (1,2)] for v in (True,False)]
  x=[sum(row[j] for row in c) for j in (0,1)];b=[sum(row) for row in c]
  if min(x)<=0 or min(b)<=0:excluded.append(dict(week=str(w),reason='zero row or class total'));continue
  A=[[F(c[i][j],x[j]) for j in (0,1)] for i in (0,1)]
  assert mul(A,x)==b
  result.append(dict(week=str(w),year=w.year,counts=c,x=x,b=b,A=A))
 return result,excluded
def from_energy():
 p=ROOT/'data'/'neso_gb_daily_2021_2025.csv';m=json.loads((ROOT/'data'/'neso_gb_manifest.json').read_text());assert digest(p)==m['daily_sha256']
 rr=[(date.fromisoformat(r['date']),int(r['solar_ticks']),int(r['wind_ticks'])) for r in csv.DictReader(p.open())]
 assert len(rr)==m['complete_days']==len(set(r[0] for r in rr))
 assert sum(r[1] for r in rr)==m['solar_ticks'] and sum(r[2] for r in rr)==m['wind_ticks']
 return weeks_from_daily(rr)
def from_mobility(n):
 d=ROOT/'data'/'recent_mobility';allrows=[]
 s={int(r['year']):r for r in csv.DictReader((d/'annual_coverage.csv').open()) if r['network']==n}
 assert json.loads((d/f'{n}_cross_year_id_check.json').read_text())['cross_year_intersection']==0
 status=list(csv.DictReader((d/'archive_intake_status.csv').open()))
 for y in (2024,2025):
  assert len([r for r in status if r['network']==n and r['month'][:4]==str(y) and r['status']=='verified_processed'])==12
  p=d/f'{n}_{y}_daily.csv';r=[(date.fromisoformat(z['date']),int(z['customer']),int(z['subscriber'])) for z in csv.DictReader(p.open())]
  assert len(r)==int(s[y]['calendar_days'])==len({z[0] for z in r})
  assert sum(z[1]+z[2] for z in r)==int(s[y]['retained']);allrows+=r
 return weeks_from_daily(allrows)
def scale_diagnostic(f,qa):
 A,M0,N0,_,_,_,_,rho,*_=f
 x=invsolve(A,[F(1),rho]);assert min(x)>0
 p=invsolve(A,mul(M0,x));r=invsolve(A,mul(N0,x))
 C=max([F(0)]+[v/(k*xi) for k in (1,4) for xi,pi,ri in zip(x,p,r) for v in (pi,ri)])
 cap=min([F(1)]+([1/C] if C>0 else [])+[1/(k*C-pi/xi) for k in (1,4) for xi,pi in zip(x,p) if k*C>pi/xi])
 for s in [F(0),cap/2,cap]+([min(F(1),cap+F(1,100000))] if cap<1 else []):
  assert (stress_interval(A,[scale(s,row) for row in M0],[scale(s,row) for row in N0],x)is not None)==(s<=cap);qa['r05_scale_boundary']+=1
 return dict(det=str(det(A)),condition_2=float(np.linalg.cond(np.array(A,dtype=float))),scale_cap=str(cap),scale_cap_float=float(cap),a1=str(A[0][0]),a2=str(A[0][1]),inverse_amplification=float(1/abs(A[0][1]-A[0][0])))
def decomposition(name,ws,f,radii,qa):
 A,M0,N0,_,_,_,_,rho,_,_,ratio_model=f
 a1,a2=A[0];d=a2-a1;assert d!=0
 rows=[]
 for w in ws:
  p=share(w['x']);W=F(w['b'][0]);T=F(sum(w['b']));r=W/T
  shift=((1-p)*(w['A'][0][0]-a1)+p*(w['A'][0][1]-a2))/d
  oracle=share(invsolve(A,w['b']));assert oracle-p==shift;qa['r05_profile_error_identity']+=1
  for method,k,rad in [('Pooled',rho,radii['9/10'][1]),('Ridge-total',ratio_model(w),radii['ridge']['9/10'][1])]:
   b=forecast_b(W,k);T0=sum(b);r0=W/T0
   pred=share(invsolve(A,b));mi=(r0-r)/d
   assert pred-p==mi+shift and pred==(r0-a1)/d;qa['r05_signed_decomposition']+=1
   # Sharp extrapolation on fixed-profile mass interval, verify exact endpoint inversion.
   interval=total_interval(W,T0,rad) if rad is not None else None
   if interval:
    a,z=interval
    ends=sorted([(W/z-a1)/d,(W/a-a1)/d])
    oracle_ends=sorted([share(invsolve(A,[W,v-W])) for v in (a,z)])
    assert ends==oracle_ends;qa['r05_sharp_crisp_endpoints']+=1
   else:ends=[None,None]
   rows.append(dict(source=name,week=w['week'],year=w['year'],method=method,truth=str(p),prediction=str(pred),oracle=str(oracle),mass_component=str(mi),profile_component=str(shift),signed_error=str(pred-p),cancellation=int(mi*shift<0),crisp_lo='' if ends[0] is None else str(ends[0]),crisp_hi='' if ends[1] is None else str(ends[1])))
 return rows
def annual_summary(rows,metas,diag):
 results=[]
 for name in sorted({r['source'] for r in rows}):
  for y in sorted({r['year'] for r in rows if r['source']==name}):
   for method in ('Pooled','Ridge-total'):
    rr=[r for r in rows if r['source']==name and r['year']==y and r['method']==method];n=len(rr)
    av=lambda k:sum(abs(F(r[k])) for r in rr)/n
    results.append(dict(source=name,year=y,method=method,n=n,mae_pp=float(100*av('signed_error')),mass_component_mae_pp=float(100*av('mass_component')),profile_component_mae_pp=float(100*av('profile_component')),opposite_sign=sum(r['cancellation'] for r in rr)))
 return results
def run():
 en,ex=from_energy();split={'GB-grid':([w for w in en if w['year'] in (2021,2022)],[w for w in en if w['year']==2023],[w for w in en if w['year'] in (2024,2025)])}
 exclusions={'GB-grid':ex}
 for n,name in [('divvy','Chicago-2025'),('bluebikes','Boston-2025')]:
  w,ex=from_mobility(n);a=[z for z in w if z['year']==2024];split[name]=(a[:26],a[26:],[z for z in w if z['year']==2025]);exclusions[name]=ex
 qa=Counter();meta=[];rs=[];ss=[];ms=[];ts=[];idx=[];weekly=[];decomp=[];diags=[]
 # Retain all R04 index entries, adding new domain cases. Idempotent reruns.
 old=[r for r in json.loads((ROOT/'docs'/'forecast_index.json').read_text()) if r['origin'] not in split]
 for name,(tr,cal,te) in split.items():
  assert tr[-1]['week']<cal[0]['week'] and cal[-1]['week']<te[0]['week']
  for k,ws in [('fit',tr),('cal',cal),('test',te)]:
   for w in ws:weekly.append(dict(source=name,split=k,week=w['week'],early_class1=w['counts'][0][0],early_class2=w['counts'][0][1],late_class1=w['counts'][1][0],late_class2=w['counts'][1][1]))
  f,radii,qs=fit_cal(name,tr,cal)
  diags.append({'source':name,**scale_diagnostic(f,qa)})
  m,r,z,match,tot,a=evaluate(name,name,tr,cal,te,f,radii,qs,qa)
  m['domain']='energy' if name=='GB-grid' else 'mobility'; m['mass_unit']='0.5 MWh' if name=='GB-grid' else 'trips'
  m['class2']='reported wind' if name=='GB-grid' else 'members'
  a['metadata']=m
  decomp+=decomposition(name,te,f,radii,qa)
  meta.append(m);rs+=r;ss+=z;ms+=match;ts+=tot
  filename=f'forecast_{name}_to_{name}.json';idx.append(dict(origin=name,target=name,file=filename))
  (ROOT/'docs'/filename).write_text(json.dumps(a,separators=(',',':'),allow_nan=False))
 for k,rr in [('weekly',weekly),('decisions',rs),('summary',ss),('matched',ms),('totals',ts),('decomposition',decomp),('decomposition_annual',annual_summary(decomp,meta,diags))]:export_csv(OUT/f'r05_{k}.csv',rr)
 for name,obj in [('metadata',meta),('qa',dict(qa,decision_rows=len(rs),decomposition_rows=len(decomp))),('scale_diagnostic',diags),('weekly_exclusions',exclusions)]: (OUT/f'r05_{name}.json').write_text(json.dumps(obj,indent=2,allow_nan=False))
 (ROOT/'docs'/'forecast_index.json').write_text(json.dumps(idx+old,indent=2))
 print('QA',dict(qa),'decision rows',len(rs),'decomposition rows',len(decomp))
if __name__=='__main__':run()
