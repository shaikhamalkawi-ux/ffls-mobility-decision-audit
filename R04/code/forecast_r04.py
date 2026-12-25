"""Friday information-set forecast: no observed future weekend total enters forecast."""
from audit_r04 import *
import numpy as np
from datetime import date,timedelta
PRIMARY_S,PRIMARY_E=F(1,10),F(1,10)
NOM=[F(9,10),F(19,20)]
T0=F(3,4)
def nyc_weeks():
 groups=defaultdict(list);ex=[]
 for y in (2022,2023):
  p=ROOT/'data'/f'nyc_{y}_daily.csv';m=json.loads((ROOT/'data'/f'nyc_{y}_manifest.json').read_text())
  assert hashlib.sha256(p.read_bytes()).hexdigest()==m['daily_sha256']
  for row in csv.DictReader(p.open()):
   d=date.fromisoformat(row['date']);groups[d-timedelta(days=d.weekday())].append((d,int(row['customer']),int(row['subscriber'])))
 rows=[]
 for w,rr in sorted(groups.items()):
  if len(rr)!=7 or w.year!=(w+timedelta(days=6)).year:
   ex.append(dict(week=str(w),days=len(rr),reason='incomplete or cross-year'));continue
  c=[[sum(r[j]for r in rr if (r[0].weekday()<5)==v)for j in (1,2)]for v in (True,False)]
  x=[sum(a[j]for a in c)for j in (0,1)];b=[sum(a)for a in c]
  if min(x)<=0 or min(b)<=0:ex.append(dict(week=str(w),days=len(rr),reason='zero class/day-type'));continue
  A=[[F(c[i][j],x[j])for j in (0,1)]for i in (0,1)];assert mul(A,x)==b
  rows.append(dict(week=str(w),year=w.year,counts=c,x=x,b=b,A=A))
 return rows,ex
def critical(c,T,W,t,initial):
 """Infimum fractional radius at first possible loss of the original issue; attained flag."""
 if initial not in ('above','below'):return None,False
 L,U=c['L'],c['U'];sl=max(W,sum(L));sh=sum(U)
 a,b=(L[1]/t,U[0]/(1-t)) if initial=='above' else (L[0]/(1-t),U[1]/t)
 lo=max(sl,a);hi=min(sh,b)
 if lo>hi:return None,False
 def eligible(z):return sl<=z<=sh and (a<z<b if initial=='above' else a<=z<=b)
 if lo==hi and not eligible(lo):return None,False
 if initial=='above' and a>=b:return None,False
 endpoint=clamp(T,lo,hi);return abs(endpoint-T)/T,eligible(endpoint)
def forecast_b(W,rho):return [F(W),F(W)*rho]
def total_interval(W,T,q):
 return (max(F(W),(1-q)*T),(1+q)*T)
def rank_unbounded(scores,coverage):
 k=math.ceil((len(scores)+1)*coverage)
 return k,sorted(scores)[k-1] if k<=len(scores) else None
def setup(train):
 A,M,N,p,month,l,u=setdata(train)
 rho=F(sum(w['b'][1]for w in train),sum(w['b'][0]for w in train))
 # Polynomial-free direct predictor: exact fixed feature recipe, ridge on log-volume + season.
 def feat(w):
  i=date.fromisoformat(w['week']).timetuple().tm_yday;ang=2*math.pi*(i-1)/365.25
  return np.array([math.log(w['b'][0]),math.sin(ang),math.cos(ang)])
 X=np.array([feat(w)for w in train]);mu=X[:,0].mean();sd=X[:,0].std() or 1.0;X[:,0]=(X[:,0]-mu)/sd;X=np.column_stack([np.ones(len(X)),X])
 y=np.array([float(share(w['x']))for w in train]); beta=np.linalg.solve(X.T@X+np.diag([0,1,1,1]),X.T@y)
 def point(w):
  z=feat(w);z[0]=(z[0]-mu)/sd
  return F(str(round(float(np.clip(np.r_[1,z]@beta,0,1)),12)))
 ratio_y=np.log(np.array([w['b'][1]/w['b'][0]for w in train]));rbeta=np.linalg.solve(X.T@X+np.diag([0,1,1,1]),X.T@ratio_y)
 rmin=min(F(w['b'][1],w['b'][0])for w in train);rmax=max(F(w['b'][1],w['b'][0])for w in train)
 def ratio_point(w):
  z=feat(w);z[0]=(z[0]-mu)/sd
  v=float(np.r_[1,z]@rbeta);val=math.exp(max(math.log(float(rmin)),min(math.log(float(rmax)),v)))
  return clamp(F(str(round(val,12))),rmin,rmax)
 return A,M,N,p,month,l,u,rho,point,dict(beta=list(beta),log_weekday_mean=mu,log_weekday_sd=sd,ratio_beta=list(rbeta),rmin=str(rmin),rmax=str(rmax)),ratio_point
def observed_history(ws,initial):
 previous=initial
 for w in ws:
  yield w,previous
  previous=share(w['x'])
def point_methods(w,f,previous,local):
 A,M,N,p,months,l,u,rho,point,_,ratio_point=f
 d={'Pooled prior':p,'Month prior':months[int(w['week'][5:7])],'Direct ridge':point(w)}
 if local:d['Previous week']=previous
 return d
def fit_cal(name,train,cal):
 f=setup(train);A,M,N,p,months,l,u,rho,point,coef,ratio_point=f
 scores=[abs(F(sum(w['b']))-sum(forecast_b(w['b'][0],rho)))/sum(forecast_b(w['b'][0],rho))for w in cal]
 radii={str(c):rank_unbounded(scores,c)for c in NOM}
 rs=[abs(F(sum(w['b']))-sum(forecast_b(w['b'][0],ratio_point(w))))/sum(forecast_b(w['b'][0],ratio_point(w)))for w in cal]
 radii['ridge']={str(c):rank_unbounded(rs,c)for c in NOM}
 pts=defaultdict(list)
 for w,previous in observed_history(cal,share(train[-1]['x'])):
  for m,y in point_methods(w,f,previous,True).items():pts[m].append(abs(y-share(w['x'])))
 qs={m:{str(c):quantile(v,c)for c in NOM}for m,v in pts.items()}
 return f,radii,qs
def get_support(f,b,s,e,band):
 A,M,N,*_=f;Mm=[scale(s,r)for r in M];Nn=[scale(s,r)for r in N];h=scale(e,b)
 v1,v4=[solve(A,Mm,Nn,b,h,h,k)for k in (1,4)]
 ok=v1['valid']and v4['valid']
 return v1,v4,ok
def block_ci(diffs,seed):
 vals=np.array(diffs,dtype=float);n=len(vals);rng=np.random.default_rng(seed)
 starts=rng.integers(n,size=(2000,math.ceil(n/4)));idx=(starts[:,:,None]+np.arange(4))%n
 v=vals[idx.reshape(2000,-1)[:,:n]].mean(axis=1)
 return [float(vals.mean()),float(np.quantile(v,.025)),float(np.quantile(v,.975))]
def evaluate(origin,target,train,cal,test,f,radii,qs,qa):
 A,M,N,p,months,l,u,rho,point,coef,ratio_point=f
 rows=[];weeks=[];point_errors=defaultdict(list);crit=[];totals=[]
 local=origin==target
 def append(w,method,nom,t,iv,ad,truth,Tband,pointpred=None,critinfo=None):
  # For invalid supports use unconstrained [0,1] strictly for unconditional diagnostic,
  # record actual admission separately and force deferral.
  iv=iv or FULL;v=verdict(iv,t,ad);actual='above'if truth>=t else'below';err=v!='defer' and v!=actual
  if err:assert not inside(truth,iv);qa['wrong_implies_share_miss']+=1
  margin=iv[0]-t if v=='above' else t-iv[1] if v=='below' else None
  hasT=Tband is not None;tin=hasT and inside(F(sum(w['b'])),Tband)
  rows.append(dict(origin=origin,target=target,week=w['week'],method=method,nominal=nom,threshold=str(t),admitted=int(ad),truth=str(truth),point=''if pointpred is None else str(pointpred),lo=str(iv[0]),hi=str(iv[1]),width=float(iv[1]-iv[0]),covered=int(inside(truth,iv)),decision=v,actual=actual,error=int(err),margin=''if margin is None else str(margin),total_in_band=''if not hasT else int(tin),error_total_out=''if not hasT else int(err and not tin),error_total_in=''if not hasT else int(err and tin),critical='' if critinfo is None or critinfo[0] is None else str(critinfo[0]),critical_attained=''if critinfo is None or critinfo[0] is None else int(critinfo[1])))
 for w,previous in observed_history(test,share(cal[-1]['x']) if local else p):
  W=w['b'][0];truth=share(w['x']);Tact=sum(w['b']);bh=forecast_b(W,rho);T=sum(bh);assert bh[0]==W and T>=W
  # label-invariant forecast b based on W only; observed total appears only in diagnostic below.
  pointpreds=point_methods(w,f,previous,local)
  masked={**w,'b':[W,1000000000+w['b'][1]],'x':[99999,1],'counts':[[0,0],[0,0]]}
  assert point_methods(masked,f,previous,local)==pointpreds and ratio_point(masked)==ratio_point(w);qa['masked_future_invariance']+=1
  rh=ratio_point(w);br=forecast_b(W,rh);Tr=sum(br)
  bandsr={str(c):total_interval(W,Tr,radii['ridge'][str(c)][1]) if radii['ridge'][str(c)][1] is not None else None for c in NOM}
  ar,bb,okr=get_support(f,br,PRIMARY_S,PRIMARY_E,None)
  rcenter=share(invsolve(A,br));point_errors['Ridge-total FFLS center (unclipped)'].append(float(abs(rcenter-truth)))
  point_errors['Ridge-total FFLS center (clipped diagnostic)'].append(float(abs(clamp(rcenter,*FULL)-truth)))
  for k,v in pointpreds.items():point_errors[k].append(float(abs(v-truth)))
  x=invsolve(A,bh);center=share(x);point_errors['Forecast FFLS center (unclipped)'].append(float(abs(center-truth)))
  point_errors['Forecast FFLS center (clipped diagnostic)'].append(float(abs(clamp(center,*FULL)-truth)))
  xo=invsolve(A,w['b']);point_errors['Observed total inversion (diagnostic)'].append(float(abs(share(xo)-truth)))
  bands={str(c):total_interval(W,T,radii[str(c)][1]) if radii[str(c)][1] is not None else None for c in NOM}
  totals.append(dict(origin=origin,target=target,week=w['week'],weekday=W,observed_total=Tact,predicted_total=str(T),relative_abs_error=float(abs(T-Tact)/Tact),band90_lo=str(bands['9/10'][0])if bands['9/10']else'',band90_hi=str(bands['9/10'][1])if bands['9/10']else'',covered90=int(inside(F(Tact),bands['9/10']))if bands['9/10']else 1,relative_width90=float((bands['9/10'][1]-bands['9/10'][0])/T)if bands['9/10']else None,covered95=int(inside(F(Tact),bands['19/20']))if bands['19/20']else 1,ridge_predicted_total=str(Tr),ridge_total_covered90=int(inside(F(Tact),bandsr['9/10']))if bandsr['9/10']else 1,ridge_relative_abs_error=float(abs(Tr-Tact)/Tact)))
  weekdata=dict(week=w['week'],W=W,observed_weekend=w['b'][1],actual=w['x'],truth=str(truth),T_hat=str(T),bands=enc(bands),ridge_T_hat=str(Tr),ridge_bands=enc(bandsr),ridge_ratio=str(rh),point={k:str(v)for k,v in pointpreds.items()})
  weeks.append(weekdata)
  for t in THRESHOLDS:
   for c in NOM:
    band=bandsr[str(c)];iv=band_bounds(bb,*band)if okr and band else None
    if iv:assert iv==vertex_oracle(bb,*band);qa['ridge_band_vertex']+=1
    append(w,'FFLS ridge total',str(c),t,iv,okr and iv is not None,truth,band,rcenter)
   for k,v in pointpreds.items():
    append(w,k,'raw',t,(v,v),True,truth,None,v)
    for c in NOM:
     q=qs[k][str(c)][1];append(w,k,str(c),t,inflate((v,v),q),True,truth,None,v)
   for c in NOM:
    band=bands[str(c)]
    if band:
     # Profile bounds on ratio r in interval [W/B,W/A]; existence iff lower profile <= r_high and upper profile >= r_low.
     iv=interval_affine(F(W)/band[1],F(W)/band[0],l,u)
     assert iv==affine_oracle(F(W)/band[1],F(W)/band[0],l,u);qa['profile_projection']+=1
     append(w,'Weekday profile',str(c),t,iv,iv is not None,truth,band)
    else:append(w,'Weekday profile',str(c),t,None,False,truth,None)
  for s,e in itertools.product(S,E):
   a,b,ok=get_support(f,bh,s,e,None)
   ao,bo,oko=get_support(f,w['b'],s,e,None)
   suffix=f' s{float(s):.2f} e{float(e):.2f}'
   v=band_bounds(b,T,T) if ok else None;vo=band_bounds(bo,F(Tact),F(Tact)) if oko else None
   if ok:assert v==vertex_oracle(b,T,T);qa['forecast_exact_vertex']+=1
   if oko:assert vo==vertex_oracle(bo,F(Tact),F(Tact));qa['oracle_exact_vertex']+=1
   for t in THRESHOLDS:
    d0=verdict(v or FULL,t,ok);cr=critical(b,T,F(W),t,d0) if ok else (None,False)
    if cr[0] is not None:
     q,att=cr;bb=total_interval(W,T,q);vv=band_bounds(b,*bb)
     assert (verdict(vv,t,True)=='defer')==att;qa['critical_boundary']+=1
     if q>0:
      vv=band_bounds(b,*total_interval(W,T,q/2));assert verdict(vv,t,True)==d0;qa['critical_below']+=1
     vv=band_bounds(b,*total_interval(W,T,q+F(1,10000)));assert verdict(vv,t,True)=='defer';qa['critical_above']+=1
    append(w,'FFLS forecast exact'+suffix,'raw',t,v,ok,truth,(T,T),center,cr)
    append(w,'FFLS observed exact'+suffix,'diagnostic',t,vo,oko,truth,(F(Tact),F(Tact)),share(xo))
    for c in NOM:
     band=bands[str(c)];iv=band_bounds(b,*band)if ok and band else None
     if iv:
      assert iv==vertex_oracle(b,*band) and iv[0]<=v[0]<=v[1]<=iv[1];qa['band_vertex_nesting']+=1
      z=verdict(iv,t,True)
      if z!='defer':assert z==d0;qa['forecast_issue_nesting']+=1
     append(w,'FFLS calibrated total'+suffix,str(c),t,iv,ok and iv is not None,truth,band,center,cr)
 # homogeneity: predicted center is constant for a city-pair
 centers={str(share(invsolve(A,forecast_b(w['b'][0],rho))))for w in test};assert centers=={str(p)};qa['homogeneity_equals_prior']+=1
 # summary exact nominal/threshold groups
 g=defaultdict(list)
 for r in rows:g[r['method'],r['nominal'],r['threshold']].append(r)
 summ=[]
 for (method,nom,t), rr in g.items():
  n=len(rr);issued=[r for r in rr if r['decision']!='defer'];err=sum(r['error']for r in issued);totalrr=[r for r in rr if r['total_in_band']!='']
  summ.append(dict(origin=origin,target=target,method=method,nominal=nom,threshold=t,n=n,admitted=sum(r['admitted']for r in rr),covered=sum(r['covered']for r in rr),covered_admitted=sum(r['covered']for r in rr if r['admitted']),width=sum(r['width']for r in rr)/n,issued=len(issued),errors=err,error_fraction=err/len(issued)if issued else None,defer=n-len(issued),total_covered=sum(r['total_in_band']for r in totalrr)if totalrr else None,error_total_in=sum(r['error_total_in']for r in totalrr)if totalrr else None,error_total_out=sum(r['error_total_out']for r in totalrr)if totalrr else None))
 # Coverage match by prelabel interval margin, fixed budgets, plus native primary matched budget.
 primary='FFLS calibrated total s0.10 e0.10';mm=[(primary,'9/10',str(T0)),('Weekday profile','9/10',str(T0)),('FFLS ridge total','9/10',str(T0))]+[(m,c,str(T0))for m in pointpreds for c in ('raw','9/10')]
 pk=sum(r['decision']!='defer'for r in g[primary,'9/10',str(T0)])
 budgets=[('fixed10',math.floor(len(test)*.10)),('fixed20',math.floor(len(test)*.20)),('fixed40',math.floor(len(test)*.40)),('FFLS native',pk)]
 matched=[]
 for key in mm:
  rr=sorted([r for r in g[key]if r['decision']!='defer'],key=lambda r:(-F(r['margin']),r['week']))
  for label,k in budgets:
   matched.append(dict(origin=origin,target=target,method=key[0],nominal=key[1],budget=label,k=k,available=int(k>0 and len(rr)>=k),native_issued=len(rr),errors=sum(r['error']for r in rr[:k])if k>0 and len(rr)>=k else None))
 meta=enc(dict(origin=origin,target=target,fit=len(train),cal=len(cal),test=len(test),fit_dates=[train[0]['week'],train[-1]['week']],cal_dates=[cal[0]['week'],cal[-1]['week']],test_dates=[test[0]['week'],test[-1]['week']],A=A,M0=M,N0=N,rho=rho,profile_l=l,profile_u=u,total_radii=radii,share_radii=qs,prior=p,months=months,ridge=coef,mae={k:sum(v)/len(v)for k,v in point_errors.items()},paired_mae_ci_vs_ridge=block_ci(np.array(point_errors['Forecast FFLS center (unclipped)'])-point_errors['Direct ridge'],20261225),total_mape=sum(r['relative_abs_error']for r in totals)/len(totals),total_coverage90=sum(r['covered90']for r in totals),total_coverage95=sum(r['covered95']for r in totals),ridge_total_coverage90=sum(r['ridge_total_covered90']for r in totals),ridge_total_mape=sum(r['ridge_relative_abs_error']for r in totals)/len(totals),total_relative_width90=sum(r['relative_width90']for r in totals if r['relative_width90'] is not None)/len(totals)))
 # Pairwise bootstrap difference in per-week wrong-issued (defer incurs zero wrong-issued; report coverage separately).
 frow=g[primary,'9/10',str(T0)];rrow=g['Direct ridge','9/10',str(T0)]
 meta['wrong_issue_diff_ci_vs_ridge']=block_ci([a['error']-b['error']for a,b in zip(frow,rrow)],20261225)
 app=dict(metadata=meta,weeks=weeks,summary=summ,matched=matched)
 print(origin,'->',target,'fit/cal/test',len(train),len(cal),len(test),'total coverage',meta['total_coverage90'],'MAE',meta['mae'],flush=True)
 return meta,rows,summ,matched,totals,app
def interval_affine(rlo,rhi,l,u):
 lo,hi=FULL
 for a,b in [(l[1]-l[0],rhi-l[0]),(u[0]-u[1],u[0]-rlo)]:
  if a>0:hi=min(hi,b/a)
  elif a<0:lo=max(lo,b/a)
  elif b<0:return None
 return (lo,hi)if lo<=hi else None
def affine_oracle(rlo,rhi,l,u):
 ps={F(0),F(1)}
 for q,r in [(l,rhi),(u,rlo)]:
  if q[0]!=q[1]:ps.add((r-q[0])/(q[1]-q[0]))
 ok=[p for p in ps if 0<=p<=1 and (1-p)*l[0]+p*l[1]<=rhi and (1-p)*u[0]+p*u[1]>=rlo]
 return (min(ok),max(ok))if ok else None
def run(skip_nyc=False):
 ws,_=indego();splits={'Philadelphia':tuple([w for w in ws if w['year']==y]for y in (2023,2024,2025))}
 for s,ws,y in [('DC',weekday_weeks('DC-weekday'),2011),('Chicago',weekday_weeks('Chicago-weekday'),2018),('Boston',boston_weeks(),2016)]:
  train=[w for w in ws if w['year']==y];splits[s]=(train[:26],train[26:],[w for w in ws if w['year']==y+1])
 if not skip_nyc:
  ws,ex=nyc_weeks();train=[w for w in ws if w['year']==2022];splits['NYC']=(train[:26],train[26:],[w for w in ws if w['year']==2023])
  (OUT/'nyc_week_exclusions.json').write_text(json.dumps(ex,indent=2))
 pairs=[(k,k)for k in splits]+([(k,'NYC')for k in splits if k!='NYC']if 'NYC' in splits else [])
 qa=Counter();meta=[];rs=[];ss=[];ms=[];ts=[];idx=[];weekly=[]
 for s,(tr,cal,te)in splits.items():
  for label,ws in [('fit',tr),('cal',cal),('test',te)]:
   for w in ws:weekly.append(dict(source=s,split=label,week=w['week'],weekday_short=w['counts'][0][0],weekday_long=w['counts'][0][1],weekend_short=w['counts'][1][0],weekend_long=w['counts'][1][1]))
 for o,t in pairs:
  tr,cal,_=splits[o];te=splits[t][2];f,radii,qs=fit_cal(o,tr,cal);m,r,z,match,tot,a=evaluate(o,t,tr,cal,te,f,radii,qs,qa)
  meta.append(m);rs+=r;ss+=z;ms+=match;ts+=tot;filename=f'forecast_{o}_to_{t}.json';idx.append(dict(origin=o,target=t,file=filename))
  (ROOT/'docs'/filename).write_text(json.dumps(a,separators=(',',':'),allow_nan=False))
 prefix='preflight_'if skip_nyc else 'forecast_'
 for name,v in [('weekly',weekly),('decisions',rs),('summary',ss),('matched',ms),('totals',ts)]:export_csv(OUT/(prefix+name+'.csv'),v)
 (OUT/(prefix+'metadata.json')).write_text(json.dumps(meta,indent=2,allow_nan=False));(OUT/(prefix+'qa.json')).write_text(json.dumps(dict(qa,decision_rows=len(rs)),indent=2))
 (ROOT/'docs'/'forecast_index.json').write_text(json.dumps(idx));print('QA',dict(qa),'decision rows',len(rs),flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--skip-nyc',action='store_true');args=p.parse_args();run(args.skip_nyc)
