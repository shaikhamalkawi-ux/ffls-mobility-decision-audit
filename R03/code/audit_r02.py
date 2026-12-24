"""Exact two-source study and mass-conditioned FFLS audit. Python stdlib."""
from audit import *
from fractions import Fraction as F
import sys
DATA2=ROOT/'data/divvy_daily_study.csv'
OUT=ROOT/'results'
def weekday_weeks(kind):
    groups=collections.defaultdict(list)
    if kind=='DC-weekday':
        assert hashlib.sha256(DATA.read_bytes()).hexdigest()==SHA
        rs=[(r['dteday'],int(r['casual']),int(r['registered']))for r in csv.DictReader(DATA.open())]
    else:
        manifest=json.loads((ROOT/'data/divvy_manifest.json').read_text())
        assert hashlib.sha256(DATA2.read_bytes()).hexdigest()==manifest['daily_sha256']
        rs=[(r['date'],int(r['customer']),int(r['subscriber']))for r in csv.DictReader(DATA2.open())]
    assert len(rs)==len({r[0]for r in rs})
    for d,c,r in rs:
        d=date.fromisoformat(d);w=d-timedelta(days=d.weekday()); groups[w].append((d,c,r))
    out=[]
    for w,rs in sorted(groups.items()):
        if len(rs)!=7 or w.year!=(w+timedelta(days=6)).year:continue
        counts=[[sum(r[j]for r in rs if (r[0].weekday()<5)==k)for j in (1,2)]for k in (True,False)]
        x=[sum(row[j]for row in counts)for j in range(2)];b=[sum(row)for row in counts]
        assert min(x)>0
        A=[[F(row[j],x[j])for j in range(2)]for row in counts];assert mul(A,x)==b
        out.append(dict(week=w.isoformat(),year=w.year,counts=counts,x=x,b=b,A=A))
    return out
def bounds(sol,T):
    if not sol['valid'] or T<=0:return None,None
    L,U=sol['L'],sol['U']
    box=(L[1]/(L[1]+U[0]),U[1]/(U[1]+L[0])) if sum(L)>0 else None
    lo=max(L[1],T-U[0]);hi=min(U[1],T-L[0])
    # Every valid candidate contains center and its total is exactly T.
    assert lo<=sol['x'][1]<=hi and 0<=lo<=hi<=T
    mass=(lo/T,hi/T)
    if box is not None: assert box[0]<=mass[0]<=mass[1]<=box[1]
    return box,mass
def decide(interval,t,valid):
    if not valid:return 'invalid'
    if interval is None:return 'uncertain'
    l,u=interval
    return 'above' if l>=t else 'below' if u<t else 'uncertain'
def inside(p,interval):return interval is not None and interval[0]<=p<=interval[1]
def stress_interval(A,M,N,x):
    # All nonnegative symmetric proportional RHS stresses giving admissible
    # candidates for k=1,4; input RHS support also requires epsilon<=1.
    if min(x)<0:return None
    a=invsolve(A,mul(M,x));c=invsolve(A,mul(N,x));lo,hi=F(0),F(1)
    for k in (1,4):
        for v,ai,ci in zip(x,a,c):
            if v==0:
                if ai!=0 or ci>0:return None
            else:
                lo=max(lo,ai/(k*v),ci/(k*v))
                hi=min(hi,(v+ai)/(k*v))
    return (lo,hi) if lo<=hi else None
def audit_source(name,weeks,trainyear,testyear):
    train=[w for w in weeks if w['year']==trainyear];test=[w for w in weeks if w['year']==testyear]
    A,M0,N0=model(train);assert all(sum(A[i][j]for i in range(2))==1 for j in range(2))
    p=share([sum(w['x'][j]for w in train)for j in range(2)])
    xobs=[(w,invsolve(A,w['b']),share(w['x']))for w in test]
    prior_mae=sum(abs(p-y)for w,x,y in xobs)/len(test)
    center_mae=sum(abs(share(x)-y)for w,x,y in xobs)/len(test)
    # Additional non-inversion seasonal prior, month of week start; training only.
    monthpriors={}
    for m in range(1,13):
        ws=[w for w in train if int(w['week'][5:7])==m]
        monthpriors[m]=share([sum(w['x'][j]for w in ws)for j in range(2)]) if ws else p
    season_mae=sum(abs(monthpriors[int(w['week'][5:7])]-y)for w,x,y in xobs)/len(test)
    rows=[];certificates=[];scenarios=[]
    for w,x,truth in xobs:
        b=w['b'];T=sum(b);assert sum(x)==T
        for s in SCALES:
            M=[scale(s,row)for row in M0]; N=[scale(s,row)for row in N0]
            assert all(A[i][j]>=M[i][j]>=0 and N[i][j]>=0 for i in range(2)for j in range(2))
            window=stress_interval(A,M,N,x)
            for e in STRESSES:
                h=scale(e,b)
                f1=solve(A,M,N,b,h,h,1);f4=solve(A,M,N,b,h,h,4)
                k1,k4=bounds(f1,T),bounds(f4,T)
                both=f1['valid'] and f4['valid']; status=outcome(f1,f4)
                assert both==inside(e,window)
                assert sub(f4['y'],f1['y'])==scale(3*e,x) and sub(f4['z'],f1['z'])==scale(3*e,x)
                if both:
                    assert all(a<=b for a,b in zip(f4['L'],f1['L'])) and all(a<=b for a,b in zip(f1['U'],f4['U']))
                    assert k4[1][0]<=k1[1][0]<=k1[1][1]<=k4[1][1]
                cert=dict(source=name,week=w['week'],scale=s,stress=e,truth=truth,T=T,status=status,window=window,M=f1,TA=f4,box1=k1[0],box4=k4[0],mass1=k1[1],mass4=k4[1])
                certificates.append(enc(cert))
                m_truth=both and inside(truth,k4[1])
                common_truth=both and inside(truth,k1[1])
                box_truth=both and inside(truth,k4[0])
                for t in THRESHOLDS:
                    d1,d4=decision(f1,t),decision(f4,t)
                    q1,q4=decide(k1[1],t,f1['valid']),decide(k4[1],t,f4['valid'])
                    g=gate(d1,d4);mg=gate(q1,q4);actual='above' if truth>=t else 'below'
                    if both: assert mg==(q4 if q4 in ('above','below') else 'defer')
                    if g!='defer':assert g==mg
                    if mg!='defer' and mg!=actual:assert not m_truth
                    center='invalid' if min(x)<0 else ('above' if share(x)>=t else 'below')
                    prior='above' if p>=t else 'below'
                    season='above' if monthpriors[int(w['week'][5:7])]>=t else 'below'
                    rows.append(dict(source=name,week=w['week'],coefficient_scale=float(s),rhs_stress=float(e),threshold=float(t),truth=float(truth),actual=actual,core=status,center=center,prior=prior,season=season,M=d1,TA=d4,gate=g,strict=g if status=='shared' else 'defer',mass1=q1,mass4=q4,massgate=mg,box_truth=int(box_truth),mass_truth=int(m_truth),common_truth=int(common_truth),joint_admissible=int(both)))
    for s,e,t in itertools.product(SCALES,STRESSES,THRESHOLDS):
        rr=[r for r in rows if r['coefficient_scale']==float(s)and r['rhs_stress']==float(e)and r['threshold']==float(t)]
        rec=dict(source=name,scale=float(s),stress=float(e),threshold=float(t),n=len(rr))
        for k in ('shared','identity_fragility','admissibility_fragility','all_invalid'):rec[k]=sum(r['core']==k for r in rr)
        for k in ('center','prior','season','M','TA','gate','strict','mass1','mass4','massgate'):
            rec[k+'_issued']=sum(r[k]in ('above','below')for r in rr);rec[k+'_errors']=sum(r[k]in ('above','below')and r[k]!=r['actual']for r in rr)
        for k in ('box_truth','mass_truth','common_truth','joint_admissible'):rec[k]=sum(r[k]for r in rr)
        scenarios.append(rec)
    meta=enc(dict(source=name,train=len(train),test=len(test),train_dates=[train[0]['week'],train[-1]['week']],test_dates=[test[0]['week'],test[-1]['week']],A=A,M0=M0,N0=N0,det=A[0][0]*A[1][1]-A[0][1]*A[1][0],prior_share=p,negative_centers=sum(min(x)<0 for w,x,y in xobs),center_share_MAE=float(center_mae),prior_share_MAE=float(prior_mae),season_share_MAE=float(season_mae),systems=len(certificates),decisions=len(rows),monthpriors=monthpriors))
    weekly=[dict(source=name,week=w['week'],year=w['year'],b_work=w['b'][0],b_other=w['b'][1],actual_casual=w['x'][0],actual_member=w['x'][1])for w in weeks]
    app=dict(metadata=meta,weeks=[dict(week=w['week'],b=w['b'],actual=w['x'])for w in test],summary=scenarios)
    return meta,rows,certificates,scenarios,weekly,app
def main():
    src=[('DC-workday',load(),2011,2012),('Chicago-weekday',weekday_weeks('Chicago-weekday'),2018,2019),('DC-weekday',weekday_weeks('DC-weekday'),2011,2012)]
    allmeta=[];allrows=[];allcert=[];allsum=[];allweek=[];app={}
    for name,ws,t,v in src:
        m,r,c,s,w,a=audit_source(name,ws,t,v);allmeta.append(m);allrows+=r;allcert+=c;allsum+=s;allweek+=w;app[name]=a
        print(json.dumps(m),flush=True)
    export_csv(OUT/'decision_audit.csv',allrows);export_csv(OUT/'scenario_summary.csv',allsum);export_csv(OUT/'weekly_observations.csv',allweek)
    (OUT/'metadata.json').write_text(json.dumps(allmeta,indent=2)+'\n')
    # JSON lines, explicit exact certificates
    (OUT/'exact_certificates.jsonl').write_text('\n'.join(json.dumps(c,separators=(',',':'))for c in allcert)+'\n')
    (ROOT/'docs'/'experiment.json').write_text(json.dumps(app,separators=(',',':')))
    print('Verified systems:',len(allcert),'decisions:',len(allrows))
if __name__=='__main__':main()
