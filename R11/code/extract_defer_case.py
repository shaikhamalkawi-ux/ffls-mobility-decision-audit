"""R11: reproduce the first terminal nonempty deferral in the GB-2026 R09 cohort.
No new test period or model specification. Selection excludes empty supports and
does not use realized truth or containment. Private data/archives required only
for this forensic extraction; public replay requires just the aggregate JSON.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog

def oracle(L,U,a,b,known,W,target):
    """Independent normalized LP for class and prefix allocation variables."""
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
    p=argparse.ArgumentParser();p.add_argument('--baseline',required=True,type=Path);p.add_argument('--r09',required=True,type=Path);p.add_argument('--r10-cases',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    base=a.baseline.resolve();r09=a.r09.resolve();sys.path[:0]=[str(r09/'code'),str(base/'code')]
    from run_r06 import load_energy,data_for_partition,rms
    from run_labelled import hgb
    from run_r09 import qrank,measure
    from information_frontier import endpoints,decision,order
    import sklearn
    assert sklearn.__version__=='1.8.0'
    name='GB-2026';t=.4
    meta=json.loads((base/'results/r06_temporal_metadata.json').read_text())
    policy=pd.read_csv(r09/'results/nested_policy_rows.csv.gz')
    stage_archive=pd.read_csv(r09/'results/nested_stage_rows.csv.gz')
    fixed_archive=pd.read_csv(r09/'results/stage_rows.csv.gz')
    pick=policy[(policy['case']==name)&(policy.level==.9)&(policy['mode']=='static')&(policy.method=='Nested joint')&(policy.budget==2)&(policy.queries==2)&(policy.action==0)&(policy['empty']==0)].sort_values('date').iloc[0]
    raw,dates,fit,cal,test=load_energy(name);cut=tuple(map(int,meta['selected'].strip('()').split(',')))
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
    score=np.max(scores,axis=0);q=qrank(score[cal],.9);i=next(i for i in test if str(dates[i].date())==pick.date)
    Lprev=np.zeros(n);Uprev=np.full(n,np.inf);aprev=1.;bprev=np.inf
    stages=[];audit={'archive_rows_verified':0,'independent_lp_endpoints':0,'max_lp_endpoint_error':0.,'max_archived_width_error':0.}
    def check(row,v):
        st=measure(v,float(y[i]),t)
        for key,val in zip(['action','wrong','covered','width','empty'],st):
            if key=='width':
                err=abs(row[key]-val);assert err<1e-10,(key,row[key],val);audit['max_archived_width_error']=max(audit['max_archived_width_error'],err)
            else:assert row[key]==val,(key,row[key],val)
        audit['archive_rows_verified']+=1
    def solve(L,U,aa,bb,k):
        v=endpoints(L,U,aa,bb,k,1.,1);assert v is not None
        o=oracle(L,U,aa,bb,k,1.,1);er=max(abs(v[j]-o[j]) for j in (0,1));assert er<1e-10
        audit['independent_lp_endpoints']+=2;audit['max_lp_endpoint_error']=max(audit['max_lp_endpoint_error'],er)
        return v
    for step,(S,pm,tm,ms,ts) in enumerate(preds):
        L=np.maximum(0,pm[i]-q*tm[i]*ms);U=pm[i]+q*tm[i]*ms;aa=max(1,(1-q*ts)*tm[i]);bb=(1+q*ts)*tm[i];k={j:float(pre[i,j]) for j in S}
        Lprev=np.maximum(Lprev,L);Uprev=np.minimum(Uprev,U);aprev=max(aprev,aa);bprev=min(bprev,bb)
        v=solve(Lprev,Uprev,aprev,bprev,k)
        assert decision(v,t)==0
        for tbl in (stage_archive,policy):
            row=tbl[(tbl['case']==name)&(tbl.date==pick.date)&(tbl.level==.9)&(tbl['mode']=='static')&(tbl.method=='Nested joint')&(tbl.budget==step)]
            assert len(row)==1;check(row.iloc[0],v)
        stages.append({'query_count':step,'known_prefix_ratios':{str(j):x for j,x in k.items()},'lower':Lprev.tolist(),'upper':Uprev.tolist(),'total':[float(aprev),float(bprev)],'interval':list(v),'action':'defer'})
    assert len(stages)==3
    # R09 fixed-support comparator, with the same two revealed prefix masses.
    fp=np.column_stack([np.maximum(0,hgb().fit(X[fit],M[fit,j]/w[fit]).predict(X)) for j in range(n)])
    fp[:,0]+=np.maximum(0,1e-6-fp.sum(1));ft=fp.sum(1)
    fms=rms((z[fit]-fp[fit])/ft[fit,None],axis=0);fts=float(rms((zt[fit]-ft[fit])/ft[fit]))
    fs=np.maximum(np.max(abs(z-fp)/ft[:,None]/fms,axis=1),abs(zt-ft)/ft/fts);fq=qrank(fs[cal],.9)
    fl=np.maximum(0,fp[i]-fq*ft[i]*fms);fu=fp[i]+fq*ft[i]*fms;fa=max(1,(1-fq*fts)*ft[i]);fb=(1+fq*fts)*ft[i];fk={j:float(pre[i,j]) for j in perm[:2]}
    fv=solve(fl,fu,fa,fb,fk)
    row=fixed_archive[(fixed_archive['case']==name)&(fixed_archive.date==pick.date)&(fixed_archive.level==.9)&(fixed_archive['mode']=='static')&(fixed_archive.method=='Mass frontier')&(fixed_archive.budget==2)]
    assert len(row)==1;check(row.iloc[0],fv)
    c={'id':name,'domain':'Electricity generation — nonempty terminal deferral','source':'NESO Historic GB Generation Mix','source_url':'https://www.neso.energy/data-portal/historic-generation-mix','start_date':pick.date,'end_date':pick.date,'cutoff':'12:00 UTC','classes':['Solar','Wind','Gas'],'target_index':1,'target':'Wind','unit':'MWh','threshold':t,'nominal_level':.9,'prefix_total':float(w[i]),'queried_target_prefix':float(d['D'][i,:-1,1].sum()),'actual_total':float(T[i]),'actual_target':float(M[i,1]),'actual_share':float(y[i]),'stages':stages,'fixed_after_query':{'lower':fl.tolist(),'upper':fu.tolist(),'total':[float(fa),float(fb)],'known_prefix_ratios':{str(j):x for j,x in fk.items()},'interval':list(fv),'action':{0:'defer',1:'above',-1:'below'}[decision(fv,t)]},'selection':'First chronological nonempty terminal deferral after two queries in the GB-2026 R09 static nominal 90% nested joint policy; selected without filtering realized truth or coverage.','joint_score_le_rank':bool(score[i]<=q)}
    previous=json.loads(a.r10_cases.read_text())
    obj={'version':'R11','provenance':'Three retrospective, illustrative decisions from R09. R10 cases unmodified; R11 adds the earliest nonempty terminal deferral in the GB-2026 cohort. No new test periods, tuning or performance claims. Mass bounds normalized by W.','cases':[*previous['cases'],c],'qa':{'R10':previous['qa'],'R11_new_case':audit}}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/'r11_cases.json').write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'case':c,'qa':audit},indent=2,allow_nan=False))
if __name__=='__main__':main()
