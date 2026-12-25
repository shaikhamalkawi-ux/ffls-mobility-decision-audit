"""Exact, prospectively specified three-way calibration; no test label tuning."""
from audit_r03 import *
from collections import Counter, defaultdict
import random
FULL=(F(0),F(1))
S=[F(1,20),F(1,10),F(1,4)]
E=[F(1,20),F(1,10),F(1,5)]
D=[F(0),F(1,10),F(1,5)]
LEVELS=[F(9,10),F(19,20)]
PRIMARY='FFLS_s0.10_e0.10_d0.10'
def indego():
 p=ROOT/'data/indego_daily_study.csv';m=json.loads((ROOT/'data/indego_manifest.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==m['daily_sha256']
 groups=defaultdict(list)
 for r in csv.DictReader(p.open()):
  d=date.fromisoformat(r['date']);groups[d-timedelta(days=d.weekday())].append((d,int(r['short']),int(r['long'])))
 rows=[];excluded=[]
 for w,rs in sorted(groups.items()):
  if len(rs)!=7 or w.year!=(w+timedelta(days=6)).year or any(a+b==0 for _,a,b in rs):
   excluded.append((str(w),len(rs),'incomplete or zero total day'));continue
  counts=[[sum(r[j]for r in rs if (r[0].weekday()<5)==k)for j in (1,2)]for k in (True,False)]
  x=[sum(row[j]for row in counts)for j in range(2)];b=[sum(row)for row in counts]
  if min(x)<=0:excluded.append((str(w),len(rs),'zero class'));continue
  A=[[F(row[j],x[j])for j in range(2)]for row in counts];assert mul(A,x)==b
  rows.append(dict(week=str(w),year=w.year,counts=counts,x=x,b=b,A=A))
 return rows,excluded
def profile_interval(r,l,u):
 lo,hi=FULL
 for a,b in [(l[1]-l[0],r-l[0]),(u[0]-u[1],u[0]-r)]:
  if a>0:hi=min(hi,b/a)
  elif a<0:lo=max(lo,b/a)
  elif b<0:return None
 return (lo,hi) if lo<=hi else None
def profile_oracle(r,l,u):
 ps={F(0),F(1)}
 for q in (l,u):
  if q[0]!=q[1]:ps.add((r-q[0])/(q[1]-q[0]))
 valid=[p for p in ps if 0<=p<=1 and (1-p)*l[0]+p*l[1]<=r<=(1-p)*u[0]+p*u[1]]
 return (min(valid),max(valid)) if valid else None
def score(iv,y):return max(iv[0]-y,y-iv[1],F(0))
def inflate(iv,q):return (max(F(0),iv[0]-q),min(F(1),iv[1]+q))
def quantile(scores,c):
 n=len(scores); k=math.ceil((n+1)*c)
 return (k,sorted(scores)[k-1] if k<=n else F(1))
def verdict(iv,t,admitted=True):
 return 'defer' if not admitted else 'above' if iv[0]>=t else 'below' if iv[1]<t else 'defer'
def setdata(train):
 A,M,N=model(train)
 assert det(A)!=0
 p=share([sum(w['x'][j]for w in train)for j in range(2)])
 months={}
 for m in range(1,13):
  ws=[w for w in train if int(w['week'][5:7])==m]
  months[m]=share([sum(w['x'][j]for w in ws)for j in range(2)]) if ws else p
 l=[min(w['A'][0][j]for w in train)for j in range(2)];u=[max(w['A'][0][j]for w in train)for j in range(2)]
 return A,M,N,p,months,l,u
def from_week(w,f,qa):
 A,M0,N0,prior,months,l,u=f
 T=sum(w['b']);raw=share(invsolve(A,w['b']));p=clamp(raw,*FULL)
 m=months[int(w['week'][5:7])];r=F(w['b'][0],T)
 iv=profile_interval(r,l,u);assert iv==profile_oracle(r,l,u);qa['profile_oracle']+=1
 res={'Pooled prior':(True,(prior,prior)), 'Month prior':(True,(m,m)), 'Clipped inversion':(True,(p,p)), 'Profile envelope':(iv is not None,iv or FULL),'Always defer':(False,FULL)}
 for s,e in itertools.product(S,E):
  M=[scale(s,a)for a in M0];N=[scale(s,a)for a in N0]
  h=scale(e,w['b']);a,b=[solve(A,M,N,w['b'],h,h,k)for k in (1,4)]
  valid=a['valid'] and b['valid'];assert valid==inside(e,stress_interval(A,M,N,a['x']));qa['joint_stress']+=1
  for d in D:
   lo=(1-d)*T;hi=(1+d)*T;v1=band_bounds(a,lo,hi);v4=band_bounds(b,lo,hi)
   assert v1==vertex_oracle(a,lo,hi) and v4==vertex_oracle(b,lo,hi);qa['band_vertices']+=2
   if valid:assert v4[0]<=v1[0]<=v1[1]<=v4[1];qa['arithmetic_nesting']+=1
   res[f'FFLS_s{float(s):.2f}_e{float(e):.2f}_d{float(d):.2f}']=(valid,v4 if valid else FULL)
 return res,raw
def evaluate(name,train,cal,test,qa):
 f=setdata(train);A,M,N,p,months,l,u=f
 # Fit/calibrate first; construct test intervals only after q is frozen.
 calrows=[(w,from_week(w,f,qa)[0]) for w in cal]
 methods=list(calrows[0][1]);calibration={};caldetail=[]
 for method in methods:
  scores=[score(a[method][1],share(w['x'])) for w,a in calrows]
  qualified=[v for v,(w,a)in zip(scores,calrows)if a[method][0]]
  for c in LEVELS:
   for variant,ss in [('all',scores),('admitted',qualified)]:
    k,q=quantile(ss,c);calibration[method,c,variant]=(k,q,len(ss))
    assert sum(z<=q for z in ss)>=min(k,len(ss));qa['calibration_rank']+=1
    if k<=len(ss) and q>0:assert sum(z<q for z in ss)<k;qa['calibration_minimal']+=1
    caldetail.append(dict(source=name,method=method,nominal=str(c),mode=variant,n=len(ss),rank=k,q=str(q),q_float=float(q),cal_admission=len(qualified),cal_total=len(scores),cal_raw_covered=sum(v==0 for v in scores)))
 testrows=[(w,*from_week(w,f,qa))for w in test]
 weeks=[];detail=[];summary=[];test_mae={}
 for method in methods:
  for typ,c in [('raw',F(0))]+[(v,c)for v in ('all','admitted')for c in LEVELS]:
   k,q,n=(0,F(0),len(cal)) if typ=='raw' else calibration[method,c,typ]
   for w,x,raw in testrows:
    admitted,iv=x[method];y=share(w['x']);expanded=inflate(iv,q)
    assert expanded[0]<=iv[0]<=iv[1]<=expanded[1];assert inside(y,expanded)==(score(iv,y)<=q);qa['inflation_exact']+=1
    for t in THRESHOLDS:
     act='above'if y>=t else'below';v=verdict(expanded,t,admitted);rawv=verdict(iv,t,admitted)
     if v!='defer':assert v==rawv;qa['issue_preservation']+=1
     err=v!='defer' and v!=act
     if err:assert not inside(y,expanded);qa['wrong_implies_miss']+=1
     detail.append(dict(source=name,week=w['week'],method=method,mode=typ,nominal=str(c),threshold=str(t),admitted=int(admitted),truth=str(y),raw_lo=str(iv[0]),raw_hi=str(iv[1]),q=str(q),lo=str(expanded[0]),hi=str(expanded[1]),covered=int(inside(y,expanded)),decision=v,actual=act,error=int(err),width=float(expanded[1]-expanded[0])))
 for method in methods:
  for typ,c in [('raw',F(0))]+[(v,c)for v in ('all','admitted')for c in LEVELS]:
   for t in THRESHOLDS:
    r=[a for a in detail if a['method']==method and a['mode']==typ and a['nominal']==str(c)and a['threshold']==str(t)]
    assert len(r)==len(test)
    issued=sum(a['decision']!='defer'for a in r);err=sum(a['error']for a in r);ad=[a for a in r if a['admitted']]
    summary.append(dict(source=name,method=method,mode=typ,nominal=str(c),threshold=str(t),n=len(r),admitted=len(ad),covered=sum(a['covered']for a in r),covered_admitted=sum(a['covered']for a in ad),mean_width=sum(a['width']for a in r)/len(r),issued=issued,errors=err,correct=issued-err,defer=len(r)-issued))
 for w,x,raw in testrows:
  weeks.append(dict(week=w['week'],b=w['b'],x=w['x'],truth=str(share(w['x'])),raw_inversion=str(raw),intervals={m:dict(admitted=a,lo=str(v[0]),hi=str(v[1]))for m,(a,v)in x.items()}))
 for method in ('Pooled prior','Month prior','Clipped inversion'):
  test_mae[method]=float(sum(abs(x[method][1][0]-share(w['x']))for w,x,r in testrows)/len(test))
 test_mae['Unclipped inversion']=float(sum(abs(r-share(w['x']))for w,x,r in testrows)/len(test))
 meta=enc(dict(source=name,counts=dict(fit=len(train),cal=len(cal),test=len(test)),dates={k:[v[0]['week'],v[-1]['week']]for k,v in [('fit',train),('cal',cal),('test',test)]},A=A,M0=M,N0=N,prior=p,months=months,profile_l=l,profile_u=u,det=det(A),test_mae=test_mae,negative_centers=sum(r<0 or r>1 for w,x,r in testrows)))
 app=dict(metadata=meta,weeks=weeks,calibration=caldetail,summary=summary)
 print(name,meta['counts'],test_mae,flush=True)
 return meta,caldetail,detail,summary,app
def run():
 ws,exclude=indego()
 split={'Philadelphia':tuple([w for w in ws if w['year']==y]for y in (2023,2024,2025))}
 for name,data,y in [('DC',weekday_weeks('DC-weekday'),2011),('Chicago',weekday_weeks('Chicago-weekday'),2018),('Boston',boston_weeks(),2016)]:
  split[name]=([w for w in data if w['year']==y and int(w['week'][5:7])<=6],[w for w in data if w['year']==y and int(w['week'][5:7])>6],[w for w in data if w['year']==y+1])
 qa=Counter(); metas=[]; cals=[]; decisions=[]; summaries=[]; allweeks=[]
 for name,(train,cal,test)in split.items():
  assert set(w['week']for w in train).isdisjoint(w['week']for w in cal+test) and set(w['week']for w in cal).isdisjoint(w['week']for w in test)
  m,c,d,s,a=evaluate(name,train,cal,test,qa);metas.append(m);cals+=c;decisions+=d;summaries+=s
  (ROOT/'docs'/f'r04_{name}.json').write_text(json.dumps(a,separators=(',',':')))
  for k,v in [('fit',train),('cal',cal),('test',test)]:
   for w in v:allweeks.append(dict(source=name,split=k,week=w['week'],weekday_short=w['counts'][0][0],weekday_long=w['counts'][0][1],weekend_short=w['counts'][1][0],weekend_long=w['counts'][1][1]))
 export_csv(OUT/'r04_weekly.csv',allweeks);export_csv(OUT/'r04_calibration.csv',cals);export_csv(OUT/'r04_decisions.csv',decisions);export_csv(OUT/'r04_summary.csv',summaries)
 (OUT/'r04_metadata.json').write_text(json.dumps(metas,indent=2)+'\n')
 (OUT/'r04_qa.json').write_text(json.dumps(dict(qa,decision_rows=len(decisions),calibration_rows=len(cals),summary_rows=len(summaries),philadelphia_exclusions=exclude),indent=2)+'\n')
 print('QA',dict(qa), 'decision rows',len(decisions),flush=True)
if __name__=='__main__':run()
