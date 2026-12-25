"""Reproduce the decision-level FFLS audit using exact rational arithmetic."""
from fractions import Fraction as F
from pathlib import Path
from datetime import date,timedelta
import csv,json,hashlib,collections,itertools
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/day.csv'
SCALES=[F(0),F(1,20),F(1,10),F(1,4),F(1,2),F(1)]
STRESSES=[F(0),F(1,40),F(1,20),F(1,10),F(1,5)]
THRESHOLDS=[F(65,100),F(75,100),F(85,100)]
SHA='a6bcf826782d3c0fbfdcbeead17cd0884185a0dafe8ff10cd48a874ee7ba18be'
def add(x,y):return [a+b for a,b in zip(x,y)]
def sub(x,y):return [a-b for a,b in zip(x,y)]
def mul(A,x):return [sum(a*b for a,b in zip(row,x)) for row in A]
def scale(s,x):return [s*a for a in x]
def invsolve(A,b):
    (a,c),(d,e)=A; det=a*e-c*d
    if not det:raise ValueError('singular')
    return [(e*b[0]-c*b[1])/det,(a*b[1]-d*b[0])/det]
def load():
    assert hashlib.sha256(DATA.read_bytes()).hexdigest()==SHA
    rows=list(csv.DictReader(DATA.open(newline='')))
    assert len(rows)==731
    groups=collections.defaultdict(list)
    for r in rows:
        d=date.fromisoformat(r['dteday']); w=d-timedelta(days=d.weekday())
        assert int(r['casual'])+int(r['registered'])==int(r['cnt'])
        groups[w].append((d,int(r['workingday']),int(r['casual']),int(r['registered'])))
    assert len({r['dteday'] for r in rows})==731
    out=[]
    for w,rs in sorted(groups.items()):
        if len(rs)!=7 or w.year!=(w+timedelta(days=6)).year or sum(r[1] for r in rs)!=5:continue
        counts=[[sum(r[j] for r in rs if r[1]==k) for j in (2,3)]for k in (1,0)]
        x=[sum(row[j] for row in counts)for j in range(2)]
        b=[sum(row) for row in counts]
        A=[[F(row[j],x[j])for j in range(2)]for row in counts]
        assert mul(A,x)==b
        out.append(dict(week=w.isoformat(),year=w.year,counts=counts,x=x,b=b,A=A))
    return out
def model(train):
    # pooled profile and full observed weekly coefficient range, from 2011 only
    pooled=[[sum(w['counts'][i][j] for w in train)for j in range(2)]for i in range(2)]
    A=[[F(pooled[i][j],sum(pooled[k][j] for k in range(2)))for j in range(2)]for i in range(2)]
    M=[[A[i][j]-min(w['A'][i][j]for w in train)for j in range(2)]for i in range(2)]
    N=[[max(w['A'][i][j]for w in train)-A[i][j]for j in range(2)]for i in range(2)]
    return A,M,N
def solve(A,M,N,b,h,g,k):
    x=invsolve(A,b); y=invsolve(A,sub(scale(k,h),mul(M,x)));z=invsolve(A,sub(scale(k,g),mul(N,x)))
    assert mul(A,x)==b and add(mul(A,y),mul(M,x))==scale(k,h) and add(mul(A,z),mul(N,x))==scale(k,g)
    L=sub(x,y);U=add(x,z)
    admissible=all(a>=0 for v in (x,y,z,L)for a in v)
    return dict(x=x,y=y,z=z,L=L,U=U,valid=admissible)
def decision(sol,t):
    if not sol['valid']:return 'invalid'
    L,U=sol['L'],sol['U']
    if sum(L)<=0:return 'uncertain'
    lo=(1-t)*L[1]-t*U[0];hi=(1-t)*U[1]-t*L[0]
    return 'above' if lo>=0 else 'below' if hi<0 else 'uncertain'
def outcome(s1,s4):
    if s1['valid'] and s4['valid']:return 'shared' if (s1['y'],s1['z'])==(s4['y'],s4['z']) else 'identity_fragility'
    return 'admissibility_fragility' if s1['valid']!=s4['valid'] else 'all_invalid'
def gate(a,b):
    return a if a==b and a in ('above','below') else 'defer'
def share(x):return F(x[1],sum(x)) if isinstance(x[0],int) else x[1]/sum(x)
def safe(f):return str(f) if isinstance(f,F) else f
def enc(x):
    if isinstance(x,F):return str(x)
    if isinstance(x,dict):return {k:enc(v)for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [enc(v)for v in x]
    return x
def export_csv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    weeks=load();train=[w for w in weeks if w['year']==2011];test=[w for w in weeks if w['year']==2012]
    A,M0,N0=model(train); pooled_x=[sum(w['x'][j]for w in train)for j in range(2)]; p=share(pooled_x)
    rows=[]; exact=[]; tests=0
    for w in test:
        b=w['b'];truth=share(w['x']);x=invsolve(A,b)
        for s,e in itertools.product(SCALES,STRESSES):
            M=[scale(s,row)for row in M0]; N=[scale(s,row)for row in N0];h=g=scale(e,b)
            assert all(A[i][j]>=M[i][j]>=0 and N[i][j]>=0 for i in range(2)for j in range(2))
            assert all(b[i]>=h[i]>=0 and g[i]>=0 for i in range(2))
            f1=solve(A,M,N,b,h,g,1);f4=solve(A,M,N,b,h,g,4)
            assert sub(f4['y'],f1['y'])==invsolve(A,scale(3,h)) and sub(f4['z'],f1['z'])==invsolve(A,scale(3,g))
            tests+=1
            typ=outcome(f1,f4)
            exact.append(dict(week=w['week'],scale=s,stress=e,b=b,truth=truth,M=f1,TA=f4,status=typ))
            for t in THRESHOLDS:
                a=decision(f1,t); d=decision(f4,t);v=gate(a,d)
                actual='above' if truth>=t else 'below'
                center='invalid' if min(x)<0 else ('above' if share(x)>=t else 'below')
                prior='above' if p>=t else 'below'
                strict=v if typ=='shared' else 'defer'
                for sol,z in ((f1,a),(f4,d)):
                    if sol['valid'] and z in ('above','below'):
                        # all four support-box corners satisfy the reported predicate
                        for c,r in itertools.product([sol['L'][0],sol['U'][0]],[sol['L'][1],sol['U'][1]]):
                            assert ((1-t)*r-t*c>=0)==(z=='above')
                rows.append(dict(week=w['week'],coefficient_scale=float(s),rhs_stress=float(e),threshold=float(t),truth=float(truth),actual=actual,center=center,prior=prior,M=a,TA=d,gate=v,strict=strict,core=typ,M_correct=int(a==actual),TA_correct=int(d==actual),gate_correct=int(v==actual),strict_correct=int(strict==actual)))
    summary=[]
    for s,e,t in itertools.product(SCALES,STRESSES,THRESHOLDS):
        rr=[r for r in rows if r['coefficient_scale']==float(s)and r['rhs_stress']==float(e)and r['threshold']==float(t)]
        rec=dict(scale=float(s),stress=float(e),threshold=float(t),n=len(rr))
        for typ in ('shared','identity_fragility','admissibility_fragility','all_invalid'):rec[typ]=sum(r['core']==typ for r in rr)
        for c in ('center','prior','M','TA','gate','strict'):
            rec[c+'_issued']=sum(r[c] in ('above','below')for r in rr);rec[c+'_errors']=sum(r[c] in ('above','below')and r[c]!=r['actual']for r in rr)
        summary.append(rec)
    refs=[dict(week=w['week'],year=w['year'],b_work=w['b'][0],b_nonwork=w['b'][1],actual_casual=w['x'][0],actual_registered=w['x'][1])for w in weeks]
    center_mae=sum(abs(share(invsolve(A,w['b']))-share(w['x']))for w in test)/len(test)
    prior_mae=sum(abs(p-share(w['x']))for w in test)/len(test)
    A_val,_,_=model(train[:28]); va=train[28:]; prior_val=share([sum(w['x'][j]for w in train[:28])for j in range(2)])
    validation=dict(fit=28,validation=len(va),negative_centers=sum(min(invsolve(A_val,w['b']))<0 for w in va),center_share_MAE=float(sum(abs(share(invsolve(A_val,w['b']))-share(w['x']))for w in va)/len(va)),prior_share_MAE=float(sum(abs(prior_val-share(w['x']))for w in va)/len(va)))
    metadata=dict(validation=validation,source_sha256=SHA,train=len(train),test=len(test),train_dates=[train[0]['week'],train[-1]['week']],test_dates=[test[0]['week'],test[-1]['week']],A=A,M0=M0,N0=N0,prior_share=p,center_share_MAE=float(center_mae),prior_share_MAE=float(prior_mae),systems=tests,decisions=len(rows),negative_centers=sum(min(invsolve(A,w['b']))<0 for w in test))
    out=ROOT/'results';out.mkdir(exist_ok=True)
    export_csv(out/'weekly_observations.csv',refs);export_csv(out/'decision_audit.csv',rows);export_csv(out/'scenario_summary.csv',summary)
    (out/'exact_certificates.json').write_text(json.dumps(enc(exact),indent=1))
    (out/'metadata.json').write_text(json.dumps(enc(metadata),indent=2))
    # compact browser dataset: public aggregate observations only and frozen exact parameters
    appdata={'metadata':enc(metadata),'weeks':[dict(week=w['week'],b=w['b'],actual=w['x'])for w in test],'summary':summary}
    (ROOT/'docs'/'experiment.json').write_text(json.dumps(appdata,separators=(',',':')))
    print(json.dumps(enc(metadata),indent=2))
    for r in summary:
        if r['threshold']==.75: print(r)
if __name__=='__main__':main()
