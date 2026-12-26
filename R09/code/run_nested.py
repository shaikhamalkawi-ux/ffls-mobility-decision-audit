"""Exploratory extension after fixed-support result. Nested joint calibration."""
import argparse,sys,json
from pathlib import Path
import numpy as np,pandas as pd
from information_frontier import endpoints,decision,order
from run_r09 import qseries,measure
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();base=Path(a.baseline).resolve();out=Path(a.out)
    sys.path.insert(0,str(base/'code'))
    from run_r06 import load_energy,load_mobility,data_for_partition,rms
    from run_labelled import hgb
    meta={x['name']:x for f in ['r06_energy_metadata.json','r06_mobility_metadata.json'] for x in json.loads((base/'results'/f).read_text())};meta['GB-2026']=json.loads((base/'results/r06_temporal_metadata.json').read_text())
    rows=[];pol=[];qa={'nesting_checks':0,'joint_containment_checks':0,'nested_vs_stage_checks':0,'nonempty_to_empty':0}
    for name in ['GB','FR','GB-2026','DC','Chicago-old','Boston-old','NYC','Philadelphia','Chicago-2025','Boston-2025']:
        energy=name in ['GB','FR','GB-2026'];raw,dates,fit,cal,test=load_energy(name) if energy else load_mobility(name)
        cut=tuple(map(int,meta[name]['selected'].strip('()').split(',')));d=data_for_partition(raw,cut,fit,dates);M,T,w,y,X=(d[k] for k in ['mass','T','w','p','X']);pre=d['D'][:,:-1].sum(1)/w[:,None];n=M.shape[1];t=.4 if energy else .75;perm=order(n);z=M/w[:,None];zt=T/w;preds=[];scores=[]
        for stage in range(n):
            S=tuple(sorted(perm[:stage]));known=np.zeros_like(pre);known[:,S]=pre[:,S]
            if stage==n-1:
                # All classes' cumulative prefix masses follow from W and n-1 queries.
                j=next(j for j in range(n) if j not in S);known[:,j]=np.maximum(0,1-known.sum(1))
            xx=np.column_stack([X,pre[:,S]]) if S else X
            pm=known+np.column_stack([np.maximum(0,hgb().fit(xx[fit],(z-known)[fit,j]).predict(xx)) for j in range(n)])
            pm[:,0]+=np.maximum(0,1e-6-pm.sum(1));tm=pm.sum(1)
            ms=rms((z[fit]-pm[fit])/tm[fit,None],axis=0);ts=float(rms((zt[fit]-tm[fit])/tm[fit]))
            sc=np.maximum(np.max(abs(z-pm)/tm[:,None]/ms,axis=1),abs(zt-tm)/tm/ts);scores.append(sc);preds.append((S,pm,tm,ms,ts))
        score=np.max(scores,axis=0)
        for level in [.9,.95]:
          for mode in ['static','adaptive']:
            qs=qseries(score,cal,test,level,mode)
            for ix,i in enumerate(test):
                q=qs[ix];actual=y[i];date=str(dates[i].date());previous=None;history=[];Lprev=np.zeros(n);Uprev=np.full(n,np.inf);aprev=1.;bprev=np.inf
                for stage,(S,pm,tm,ms,ts) in enumerate(preds):
                    if np.isfinite(q):
                        L=np.maximum(0,pm[i]-q*tm[i]*ms);U=pm[i]+q*tm[i]*ms;aa=max(1,(1-q*ts)*tm[i]);bb=(1+q*ts)*tm[i];k={j:pre[i,j] for j in S}
                        def proj(L,U,aa,bb):return None if aa>bb or bb<=0 else endpoints(L,U,aa,bb,k,1.,1)
                        stage_v=proj(L,U,aa,bb);Lprev=np.maximum(Lprev,L);Uprev=np.minimum(Uprev,U);aprev=max(aprev,aa);bprev=min(bprev,bb)
                        v=proj(Lprev,Uprev,aprev,bprev)
                    else:stage_v=v=(0.,1.)
                    if score[i]<=q:
                        assert v is not None and v[0]-1e-7<=actual<=v[1]+1e-7
                        qa['joint_containment_checks']+=1
                    if v is not None:
                        assert stage_v is not None and v[0]>=stage_v[0]-1e-7 and v[1]<=stage_v[1]+1e-7
                        qa['nested_vs_stage_checks']+=1
                    if stage:
                        if previous is None:assert v is None
                        elif v is None:qa['nonempty_to_empty']+=1
                        else:assert v[0]>=previous[0]-1e-7 and v[1]<=previous[1]+1e-7
                        qa['nesting_checks']+=1
                    previous=v
                    st=measure(v,actual,t);res_stage=measure(stage_v,actual,t);rows.extend([(name,date,level,mode,'Nested joint',stage,*st),(name,date,level,mode,'Stage joint',stage,*res_stage)])
                    history.append(st);j=next((j for j,x in enumerate(history) if x[0]),stage);pol.append((name,date,level,mode,'Nested joint',stage,j,*history[j]))
        print(name,flush=True)
    cols=['case','date','level','mode','method','budget','action','wrong','covered','width','empty'];d=pd.DataFrame(rows,columns=cols);s=pd.DataFrame(pol,columns=cols[:6]+['queries']+cols[6:]);d.to_csv(out/'nested_stage_rows.csv.gz',index=False);s.to_csv(out/'nested_policy_rows.csv.gz',index=False)
    def summary(f,policy):
        keys=['case','level','mode','method','budget'];z=f.assign(issued=(f.action!=0).astype(int)).groupby(keys).agg(n=('action','size'),issued=('issued','sum'),wrong=('wrong','sum'),covered=('covered','sum'),width=('width','mean'),empty=('empty','sum')).reset_index();z['conditional_error']=z.wrong/z.issued.replace(0,np.nan);z['coverage']=z.covered/z.n;z['queries']=z.merge(f.groupby(keys).queries.mean().reset_index(),on=keys).queries if policy else z.budget
        for dd in [.1,.25,.5]:
          for lam in [0,.01,.05]:z[f'loss_d{dd}_cost{lam}']=(z.wrong+dd*(z.n-z.issued))/z.n+lam*z.queries
        return z
    summary(d,False).to_csv(out/'nested_stage_summary.csv',index=False);summary(s,True).to_csv(out/'nested_policy_summary.csv',index=False);(out/'nested_qa.json').write_text(json.dumps(qa,indent=2));print(qa,flush=True)
if __name__=='__main__':main()
