"""Three-network FFLS transfer and exact total-band audit. No test-label fitting."""
from audit_r02 import *
from collections import Counter,defaultdict
from fractions import Fraction as F
import argparse, math
DELTAS=STRESSES
def boston_weeks():
 d=ROOT/'data/boston_daily_study.csv';m=json.loads((ROOT/'data/boston_manifest.json').read_text())
 assert hashlib.sha256(d.read_bytes()).hexdigest()==m['daily_sha256']
 rs=[(date.fromisoformat(r['date']),int(r['customer']),int(r['subscriber']))for r in csv.DictReader(d.open())]
 assert len(rs)==len({r[0]for r in rs})==m['days'];assert sum(r[1]+r[2]for r in rs)==m['rows']
 groups=defaultdict(list)
 for day,c,r in rs:groups[day-timedelta(days=day.weekday())].append((day,c,r))
 out=[];excluded=[]
 for w,rs in sorted(groups.items()):
  if len(rs)!=7 or w.year!=(w+timedelta(days=6)).year:excluded.append((w.isoformat(),'incomplete or cross-year',len(rs)));continue
  counts=[[sum(r[j]for r in rs if (r[0].weekday()<5)==k)for j in (1,2)]for k in (True,False)]
  x=[sum(row[j]for row in counts)for j in range(2)];b=[sum(row)for row in counts]
  if min(x)<=0:excluded.append((w.isoformat(),'zero class',7));continue
  A=[[F(row[j],x[j])for j in range(2)]for row in counts];assert mul(A,x)==b
  out.append(dict(week=w.isoformat(),year=w.year,counts=counts,x=x,b=b,A=A))
 (OUT/'boston_eligibility.json').write_text(json.dumps(dict(observed_days=m['days'],excluded=excluded,eligible=len(out),missing_dates=sorted((date(2016,1,1)+timedelta(days=i)).isoformat() for i in range(731) if (date(2016,1,1)+timedelta(days=i)-timedelta(days=(date(2016,1,1)+timedelta(days=i)).weekday())) not in groups or not any(r[0]==date(2016,1,1)+timedelta(days=i)for r in groups[(date(2016,1,1)+timedelta(days=i))-timedelta(days=(date(2016,1,1)+timedelta(days=i)).weekday())]))),indent=2)+'\n')
 return out
def clamp(v,lo,hi):return max(lo,min(v,hi))
def band_bounds(sol,a,b):
 """Exact projection onto share for L<=q<=U, a<=q1+q2<=b, a>0."""
 if not sol['valid'] or a<=0 or b<a:return None
 L,U=sol['L'],sol['U'];lo=max(a,sum(L));hi=min(b,sum(U))
 if lo>hi:return None
 sm=clamp(U[0]+L[1],lo,hi);sx=clamp(L[0]+U[1],lo,hi)
 return (max(L[1],sm-U[0])/sm,min(U[1],sx-L[0])/sx)
def vertex_oracle(sol,a,b):
 """Independent exact vertex enumeration (no clamp). Includes degeneracies."""
 if not sol['valid']or a<=0 or b<a:return None
 L,U=sol['L'],sol['U'];v=set()
 def put(q,r):
  if L[0]<=q<=U[0] and L[1]<=r<=U[1] and a<=q+r<=b:v.add((q,r))
 for q,r in itertools.product([L[0],U[0]],[L[1],U[1]]):put(q,r)
 for t in [a,b]:
  for q in [L[0],U[0]]:put(q,t-q)
  for r in [L[1],U[1]]:put(t-r,r)
 if not v:return None
 ps=[r/(q+r)for q,r in v];return min(ps),max(ps)
def analytic_decide(sol,a,b,t):
 if not sol['valid']:return 'invalid'
 L,U=sol['L'],sol['U'];lo=max(a,sum(L));hi=min(b,sum(U))
 if a<=0 or lo>hi:return 'uncertain'
 # Failure of uniform above: exists S in [lo,hi] intersecting open interval (L2/t,U1/(1-t)).
 left=L[1]/t;right=U[0]/(1-t)
 if not (left<right and hi>left and lo<right and max(lo,left)<=min(hi,right)):return 'above'
 # Failure of uniform below: exists S in [lo,hi] intersecting closed [L1/(1-t),U2/t].
 if max(lo,L[0]/(1-t))>min(hi,U[1]/t):return 'below'
 return 'uncertain'
def det(A):return A[0][0]*A[1][1]-A[0][1]*A[1][0]
def params(ws):
 A,M,N=model(ws); assert det(A)!=0;assert all(sum(A[i][j]for i in range(2))==1 for j in range(2))
 return A,M,N
def fit(train):
 base=params(train);p=share([sum(w['x'][j]for w in train)for j in range(2)]);months={};priors={};fallback=[]
 for m in range(1,13):
  w=[a for a in train if int(a['week'][5:7])==m]
  priors[m]=share([sum(a['x'][j]for a in w)for j in range(2)]) if w else p
  if len(w)<2 or det(model(w)[0])==0:months[m]=base;fallback.append(m)
  else:months[m]=params(w)
 return base,months,p,priors,fallback
def run():
 sources={'DC':(weekday_weeks('DC-weekday'),2011,2012),'Chicago':(weekday_weeks('Chicago-weekday'),2018,2019),'Boston':(boston_weeks(),2016,2017),'DC-workday':(load(),2011,2012)}
 splits={s:([w for w in ws if w['year']==a],[w for w in ws if w['year']==b]) for s,(ws,a,b)in sources.items()}
 fits={s:fit(t)for s,(t,_)in splits.items()}
 combinations=[(a,b,'pooled')for a in ('DC','Chicago','Boston')for b in ('DC','Chicago','Boston')]+[(a,a,'monthly')for a in ('DC','Chicago','Boston')]+[('DC-workday','DC-workday','pooled')]
 summary=[];meta=[];checks=Counter();apps={}
 fields=['pair','week','coefficient_scale','rhs_stress','total_band','threshold','truth','actual','core','center','prior','season','gate','massgate','bandgate','band1','band4','band_truth','joint_admissible']
 with (OUT/'decision_audit.csv').open('w',newline='')as rf,(OUT/'exact_certificates.jsonl').open('w')as cf:
  wr=csv.DictWriter(rf,fieldnames=fields);wr.writeheader()
  for origin,target,mode in combinations:
   pair=f'{origin}_to_{target}_{mode}';train,_=splits[origin];_,test=splits[target]
   base,months,prior,prior_month,fallback=fits[origin];A0,M0,N0=base
   ctr=Counter();mae=Counter();scen=defaultdict(Counter);weekrows=[]
   # Application can reconstruct exact bands from selected fit and target observed totals.
   for w in test:
    month=int(w['week'][5:7]); A,Mv,Nv=months[month]if mode=='monthly'else base
    x=invsolve(A,w['b']);T=sum(w['b']);truth=share(w['x']);assert sum(x)==T
    ma=abs(share(x)-truth);mae['center']+=ma;mae['prior']+=abs(prior-truth);mae['season']+=abs(prior_month[month]-truth)
    ctr['negative_centers']+=min(x)<0
    weekrows.append(dict(week=w['week'],b=w['b'],actual=w['x'],month=month))
    for s in SCALES:
     M=[scale(s,row)for row in Mv];N=[scale(s,row)for row in Nv];window=stress_interval(A,M,N,x)
     assert all(A[i][j]>=M[i][j]>=0 and N[i][j]>=0 for i in range(2)for j in range(2))
     for e in STRESSES:
      h=scale(e,w['b']);f1=solve(A,M,N,w['b'],h,h,1);f4=solve(A,M,N,w['b'],h,h,4)
      both=f1['valid']and f4['valid'];core=outcome(f1,f4);ctr[core]+=1
      assert both==inside(e,window);assert sub(f4['y'],f1['y'])==scale(3*e,x)and sub(f4['z'],f1['z'])==scale(3*e,x)
      box1,m1=bounds(f1,T);box4,m4=bounds(f4,T)
      prev=[None,None];bcert=[]
      for delta in DELTAS:
       a=(1-delta)*T;b=(1+delta)*T;bi=[band_bounds(f,a,b)for f in (f1,f4)]
       for i,f in enumerate((f1,f4)):
        assert bi[i]==vertex_oracle(f,a,b);checks['vertex']+=1
        if delta==0:assert bi[i]==(m1,m4)[i];checks['zero_band']+=1
        if prev[i]:assert bi[i][0]<=prev[i][0]<=prev[i][1]<=bi[i][1];checks['nested_bands']+=1
        bx=(box1,box4)[i]
        if bi[i]and bx:assert bx[0]<=bi[i][0]<=bi[i][1]<=bx[1];checks['box_inclusion']+=1
       prev=bi
       if both:assert bi[1][0]<=bi[0][0]<=bi[0][1]<=bi[1][1];checks['arithmetic_nesting']+=1
       contained=both and inside(truth,bi[1]);bcert.append([delta,*bi])
       for t in THRESHOLDS:
        da,dd=decision(f1,t),decision(f4,t);g=gate(da,dd);mg=gate(decide(m1,t,f1['valid']),decide(m4,t,f4['valid']))
        q1,q4=decide(bi[0],t,f1['valid']),decide(bi[1],t,f4['valid']);bg=gate(q1,q4)
        assert q1==analytic_decide(f1,a,b,t) and q4==analytic_decide(f4,a,b,t);checks['threshold_breakpoint']+=2
        if g!='defer':assert g==bg==mg;checks['box_preservation']+=1
        if bg!='defer':assert bg==mg;checks['band_implies_exact']+=1
        actual='above'if truth>=t else 'below'
        if bg!='defer'and bg!=actual:assert not contained;checks['wrong_outside']+=1
        cv='invalid'if min(x)<0 else ('above'if share(x)>=t else 'below');pv='above'if prior>=t else 'below';sv='above'if prior_month[month]>=t else 'below'
        row=dict(pair=pair,week=w['week'],coefficient_scale=float(s),rhs_stress=float(e),total_band=float(delta),threshold=float(t),truth=float(truth),actual=actual,core=core,center=cv,prior=pv,season=sv,gate=g,massgate=mg,bandgate=bg,band1=q1,band4=q4,band_truth=int(contained),joint_admissible=int(both));wr.writerow(row)
        C=scen[(s,e,delta,t)];C['n']+=1;C['joint']+=both;C['truth_in']+=contained
        for k in ('center','prior','season','gate','massgate','bandgate','band1','band4'):
         if row[k]in ('above','below'):C[k+'_issued']+=1;C[k+'_errors']+=row[k]!=actual
      cert=enc(dict(pair=pair,week=w['week'],scale=s,stress=e,T=T,truth=truth,core=core,window=window,M=f1,TA=f4,band_intervals=bcert))
      cf.write(json.dumps(cert,separators=(',',':'))+'\n')
   rows=[]
   for (s,e,d,t),c in sorted(scen.items()):
    rec=dict(pair=pair,scale=float(s),stress=float(e),total_band=float(d),threshold=float(t),n=c['n'],joint=c['joint'],truth_in=c['truth_in'])
    for k in ('center','prior','season','gate','massgate','bandgate','band1','band4'):
     for v in ('issued','errors'):rec[k+'_'+v]=c[k+'_'+v]
    rows.append(rec)
   modelmeta=enc(dict(pair=pair,origin=origin,target=target,mode=mode,train=len(train),test=len(test),A=A0,M0=M0,N0=N0,det=det(A0),month_models={k:dict(A=v[0],M0=v[1],N0=v[2])for k,v in months.items()}if mode=='monthly'else {},fallback_months=fallback if mode=='monthly'else [],prior_share=prior,monthpriors=prior_month,center_share_MAE=float(mae['center']/len(test)),prior_share_MAE=float(mae['prior']/len(test)),season_share_MAE=float(mae['season']/len(test)),negative_centers=ctr['negative_centers'],statuses={k:ctr[k]for k in ('shared','identity_fragility','admissibility_fragility','all_invalid')},systems=len(test)*30,queries=len(test)*450))
   meta.append(modelmeta);summary+=rows
   # compact fields for interactive study; exact summary grouped by pair
   keys=['scale','stress','total_band','threshold','n','joint','truth_in']+[k+'_'+v for k in ('center','prior','season','gate','massgate','bandgate','band1','band4')for v in ('issued','errors')]
   a=dict(metadata=modelmeta,weeks=weekrows,summary_fields=keys,summary=[[r[k]for k in keys]for r in rows])
   (ROOT/'docs'/f'{pair}.json').write_text(json.dumps(a,separators=(',',':')))
   print(pair,len(train),len(test),modelmeta['center_share_MAE'],dict(ctr),flush=True)
 (OUT/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
 export_csv(OUT/'scenario_summary.csv',summary)
 weekly=[dict(source=s,week=w['week'],year=w['year'],b_work=w['b'][0],b_other=w['b'][1],actual_casual=w['x'][0],actual_member=w['x'][1])for s,(train,test)in splits.items()for w in train+test]
 export_csv(OUT/'weekly_observations.csv',weekly)
 (ROOT/'docs'/'experiment.json').write_text(json.dumps([dict(pair=m['pair'],origin=m['origin'],target=m['target'],mode=m['mode'],test=m['test'])for m in meta],separators=(',',':')))
 (OUT/'qa_exact.json').write_text(json.dumps(checks,indent=2)+'\n')
 print('TOTAL SYSTEMS',sum(m['systems']for m in meta),'QUERIES',sum(m['queries']for m in meta),'CHECKS',dict(checks))
if __name__=='__main__':run()
