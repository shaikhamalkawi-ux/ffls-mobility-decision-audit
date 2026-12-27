"""R10: recover two specific archived R09 decisions; do not perform a new study.

Authorized R07 prepared inputs and private R09 per-period rows are required
only for extraction. The public JSON carries two derived aggregate certificates.
R09 uses scikit-learn 1.8.0; model specification and chronological split unchanged.
"""
import argparse, hashlib, json, math, sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog

# Require sibling R09 algorithms (or repository R09/code).
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def oracle(L,U,a,b,known,W,target):
    """Independent normalized LP with separate prefix allocation variables."""
    n=len(L);N=2*n+1;E=[];f=[];A=[];v=[]
    q=np.zeros(N);q[:n]=1;E.append(q);f.append(1)
    q=np.zeros(N);q[n:2*n]=1;q[-1]=-W;E.append(q);f.append(0)
    for j in range(n):
        q=np.zeros(N);q[n+j]=1;q[j]=-1;A.append(q);v.append(0)
        for sign,m in [(1,U[j]),(-1,L[j])]:
            q=np.zeros(N);q[j]=sign;q[-1]=-sign*m;A.append(q);v.append(0)
        if j in known:
            q=np.zeros(N);q[n+j]=1;q[-1]=-known[j];E.append(q);f.append(0)
    c=np.zeros(N);c[target]=1
    sol=[linprog(s*c,A_ub=A,b_ub=v,A_eq=E,b_eq=f,bounds=[(0,None)]*(2*n)+[(1/b,1/a)],method='highs') for s in (1,-1)]
    assert all(s.success for s in sol)
    return [float(s.x[target]) for s in sol]

def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',required=True,type=Path);p.add_argument('--r09',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    base=a.baseline.resolve();r09=a.r09.resolve()
    sys.path[:0]=[str(r09/'code'),str(base/'code')]
    from run_r06 import load_energy,load_mobility,data_for_partition,rms
    from run_labelled import hgb
    from run_r09 import qrank,measure
    from information_frontier import endpoints,decision,order
    import sklearn
    assert sklearn.__version__=='1.8.0', sklearn.__version__
    meta={x['name']:x for f in ['r06_energy_metadata.json','r06_mobility_metadata.json'] for x in json.loads((base/'results'/f).read_text())}
    paths=[r09/'results'/s for s in ['nested_policy_rows.csv.gz','nested_stage_rows.csv.gz','stage_rows.csv.gz']]
    policy,stage_archive,fixed_archive=[pd.read_csv(p) for p in paths]
    result=[]; audit={'archive_rows_verified':0,'independent_lp_endpoints':0,'max_lp_endpoint_error':0.,'max_archived_width_error':0.}
    # Prespecified contextual choice: GB (daily generation), Chicago-2025
    # (modern weekly bike cohort). Within each cohort take first chronological
    # static 90% stop after exactly one query, without filtering realized error.
    for name,labels,unit,domain,src in [
        ('GB',['Solar','Wind','Gas'],'MWh','Electricity generation','NESO Historic GB Generation Mix'),
        ('Chicago-2025',['Casual/customer','Subscriber/member'],'rides','Bike sharing','Divvy System Data')]:
        energy=name=='GB';t=.4 if energy else .75
        pick=policy[(policy['case']==name)&(policy.level==.9)&(policy['mode']=='static')&(policy.method=='Nested joint')&(policy.budget==1)&(policy.queries==1)&(policy.action!=0)].sort_values('date').iloc[0]
        raw,dates,fit,cal,test=load_energy(name) if energy else load_mobility(name)
        cut=tuple(map(int,meta[name]['selected'].strip('()').split(',')))
        d=data_for_partition(raw,cut,fit,dates)
        M,T,w,y,X=(d[k] for k in ['mass','T','w','p','X']);pre=d['D'][:,:-1].sum(1)/w[:,None]
        n=M.shape[1];perm=order(n);z=M/w[:,None];zt=T/w;preds=[];scores=[]
        for step in range(n):
            S=tuple(sorted(perm[:step]));known=np.zeros_like(pre);known[:,S]=pre[:,S]
            if step==n-1:
                j=next(j for j in range(n) if j not in S);known[:,j]=np.maximum(0,1-known.sum(1))
            xx=np.column_stack([X,pre[:,S]]) if S else X
            pm=known+np.column_stack([np.maximum(0,hgb().fit(xx[fit],(z-known)[fit,j]).predict(xx)) for j in range(n)])
            pm[:,0]+=np.maximum(0,1e-6-pm.sum(1));tm=pm.sum(1)
            ms=rms((z[fit]-pm[fit])/tm[fit,None],axis=0);ts=float(rms((zt[fit]-tm[fit])/tm[fit]))
            sc=np.maximum(np.max(abs(z-pm)/tm[:,None]/ms,axis=1),abs(zt-tm)/tm/ts)
            scores.append(sc);preds.append((S,pm,tm,ms,ts))
        score=np.max(scores,axis=0);q=qrank(score[cal],.9)
        i=next(i for i in test if str(dates[i].date())==pick.date)
        Lprev=np.zeros(n);Uprev=np.full(n,np.inf);aprev=1.;bprev=np.inf
        stage=[]
        def check(row,v):
            st=measure(v,float(y[i]),t)
            for key,val in zip(['action','wrong','covered','width','empty'],st):
                if key=='width':
                    err=abs(row[key]-val);assert err<1e-10,(name,key,row[key],val);audit['max_archived_width_error']=max(audit['max_archived_width_error'],err)
                else:assert row[key]==val,(name,key,row[key],val)
            audit['archive_rows_verified']+=1
        for step,(S,pm,tm,ms,ts) in enumerate(preds[:2]):
            L=np.maximum(0,pm[i]-q*tm[i]*ms);U=pm[i]+q*tm[i]*ms;aa=max(1,(1-q*ts)*tm[i]);bb=(1+q*ts)*tm[i]
            k={j:float(pre[i,j]) for j in S}
            Lprev=np.maximum(Lprev,L);Uprev=np.minimum(Uprev,U);aprev=max(aprev,aa);bprev=min(bprev,bb)
            v=endpoints(Lprev,Uprev,aprev,bprev,k,1.,1)
            o=oracle(Lprev,Uprev,aprev,bprev,k,1.,1)
            er=max(abs(v[j]-o[j]) for j in (0,1));assert er<1e-10
            audit['independent_lp_endpoints']+=2;audit['max_lp_endpoint_error']=max(audit['max_lp_endpoint_error'],er)
            row=stage_archive[(stage_archive['case']==name)&(stage_archive.date==pick.date)&(stage_archive.level==.9)&(stage_archive['mode']=='static')&(stage_archive.method=='Nested joint')&(stage_archive.budget==step)]
            assert len(row)==1;check(row.iloc[0],v)
            stage.append({'query_count':step,'known_prefix_ratios':{str(j):x for j,x in k.items()},'lower':Lprev.tolist(),'upper':Uprev.tolist(),'total':[float(aprev),float(bprev)],'interval':list(v),'action':{0:'defer',1:'above',-1:'below'}[decision(v,t)]})
        assert stage[0]['action']=='defer' and stage[1]['action']!='defer';check(pick,stage[1]['interval'])
        # Fixed support comparator: stage-0 forecasts use identical fit and
        # features but its own single-stage static calibration (R09 fixed arm).
        S,pm,tm,ms,ts=preds[0]
        # Reproduce the exact R09 fixed-arm training expression and rank.
        fp=np.column_stack([np.maximum(0,hgb().fit(X[fit],M[fit,j]/w[fit]).predict(X)) for j in range(n)])
        fp[:,0]+=np.maximum(0,1e-6-fp.sum(1));ft=fp.sum(1)
        fms=rms((z[fit]-fp[fit])/ft[fit,None],axis=0);fts=float(rms((zt[fit]-ft[fit])/ft[fit]))
        fs=np.maximum(np.max(abs(z-fp)/ft[:,None]/fms,axis=1),abs(zt-ft)/ft/fts);fq=qrank(fs[cal],.9)
        fl=np.maximum(0,fp[i]-fq*ft[i]*fms);fu=fp[i]+fq*ft[i]*fms;fa=max(1,(1-fq*fts)*ft[i]);fb=(1+fq*fts)*ft[i]
        fk={1:float(pre[i,1])};fv=endpoints(fl,fu,fa,fb,fk,1.,1)
        fo=oracle(fl,fu,fa,fb,fk,1.,1);er=max(abs(fv[j]-fo[j]) for j in (0,1));assert er<1e-10
        audit['independent_lp_endpoints']+=2;audit['max_lp_endpoint_error']=max(audit['max_lp_endpoint_error'],er)
        row=fixed_archive[(fixed_archive['case']==name)&(fixed_archive.date==pick.date)&(fixed_archive.level==.9)&(fixed_archive['mode']=='static')&(fixed_archive.method=='Mass frontier')&(fixed_archive.budget==1)]
        assert len(row)==1; check(row.iloc[0],fv)
        result.append({'id':name,'domain':domain,'source':src,'source_url':'https://www.neso.energy/data-portal/historic-generation-mix' if energy else 'https://divvybikes.com/system-data','start_date':pick.date,'end_date':str((dates[i]+pd.Timedelta(days=0 if energy else 6)).date()),'cutoff':'12:00 UTC' if energy else 'End of Friday (first five days of week)','classes':labels,'target_index':1,'target':labels[1],'unit':unit,'threshold':t,'nominal_level':.9,'prefix_total':float(w[i]),'queried_target_prefix':float(d['D'][i,:-1,1].sum()),'actual_total':float(T[i]),'actual_target':float(M[i,1]),'actual_share':float(y[i]),'stages':stage,'fixed_after_query':{'lower':fl.tolist(),'upper':fu.tolist(),'total':[float(fa),float(fb)],'known_prefix_ratios':{'1':float(pre[i,1])},'interval':list(fv),'action':{0:'defer',1:'above',-1:'below'}[decision(fv,t)]},'selection':'First chronologically certified at query 1 in the named R09 cohort; selected without filtering realized correctness.','joint_score_le_rank':bool(score[i]<=q)})
        print(name,pick.date,'stage bounds',[(x['interval'],x['action']) for x in stage],'fixed',fv,'actual',y[i],flush=True)
    a.out.mkdir(parents=True,exist_ok=True)
    obj={'version':'R10','provenance':'Two retrospective, illustrative decisions from R09; no new test periods, tuning or performance claims. Source records not redistributed. Mass bounds normalized by observed prefix total W.','cases':result,'qa':audit}
    (a.out/'r10_cases.json').write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
    print(audit,flush=True)
if __name__=='__main__':main()
