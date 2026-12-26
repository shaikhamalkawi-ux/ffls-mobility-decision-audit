"""New experiment. Run: python run_r09.py --baseline /path/to/R07 --out results"""
import argparse,json,sys,math,time
from pathlib import Path
import numpy as np,pandas as pd
from itertools import combinations
from information_frontier import endpoints,decision,menus,order
def qrank(scores,level):
    k=math.ceil((len(scores)+1)*level-1e-10)
    if k>len(scores):return np.inf
    return float(np.partition(np.asarray(scores),max(0,k-1))[max(0,k-1)])
def qseries(score,cal,test,level,mode):
    hist=list(score[cal]);alpha=1-level;size=len(hist);out=[]
    for i in test:
        q=qrank(hist,1-alpha);out.append(q)
        if mode=='adaptive':
            miss=float(score[i]>q);alpha=float(np.clip(alpha+.01*(1-level-miss),.005,.5));hist=(hist+[score[i]])[-size:]
    return out
def measure(v,y,t):
    a=decision(v,t);return a,int(a!=0 and a!=(1 if y>=t else -1)),int(v is not None and v[0]-1e-7<=y<=v[1]+1e-7),np.nan if v is None else v[1]-v[0],int(v is None)
def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',required=True);p.add_argument('--out',required=True);a=p.parse_args();base=Path(a.baseline).resolve();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(base/'code'))
    from run_r06 import load_energy,load_mobility,data_for_partition,rms,ridge
    from run_labelled import hgb
    from scipy.optimize import linprog
    meta={x['name']:x for f in ['r06_energy_metadata.json','r06_mobility_metadata.json'] for x in json.loads((base/'results'/f).read_text())};temp=json.loads((base/'results/r06_temporal_metadata.json').read_text());meta['GB-2026']=temp
    rows=[];seq=[];oracle=[];qa={'real_lp_endpoints':0,'max_endpoint_diff':0.,'nesting_checks':0,'nonempty_to_empty':0,'score_containment_checks':0,'oracle_order_checks':0};samples=[]
    for name in ['GB','FR','GB-2026','DC','Chicago-old','Boston-old','NYC','Philadelphia','Chicago-2025','Boston-2025']:
        energy=name in ['GB','FR','GB-2026'];raw,dates,fit,cal,test=load_energy(name) if energy else load_mobility(name)
        cut=tuple(map(int,meta[name]['selected'].strip('()').split(',')));d=data_for_partition(raw,cut,fit,dates);M,T,w,y,X=(d[k] for k in ['mass','T','w','p','X']);pre=d['D'][:,:-1].sum(1);n=M.shape[1];t=.4 if energy else .75;perm=order(n);stages=[tuple(sorted(perm[:k])) for k in range(n)]
        # normalize all masses to observed prefix; no inferential availability of future labels.
        pm=np.column_stack([np.maximum(0,hgb().fit(X[fit],M[fit,j]/w[fit]).predict(X)) for j in range(n)])
        pm[:,0]+=np.maximum(0,1e-6-pm.sum(1));tm=pm.sum(1);z=M/w[:,None];zt=T/w
        ms=rms((z[fit]-pm[fit])/tm[fit,None],axis=0);ts=float(rms((zt[fit]-tm[fit])/tm[fit]))
        score=np.maximum(np.max(abs(z-pm)/tm[:,None]/ms,axis=1),abs(zt-tm)/tm/ts)
        direct={}
        for stage,S in enumerate(stages):
            xx=np.column_stack([X,pre[:,S]/w[:,None]]) if S else X
            pred=np.clip(ridge().fit(xx[fit],y[fit]).predict(xx),0,1)
            ql=np.clip(hgb('quantile',.05).fit(xx[fit],y[fit]).predict(xx),0,1);qu=np.clip(hgb('quantile',.95).fit(xx[fit],y[fit]).predict(xx),0,1);lo=np.minimum(ql,qu);hi=np.maximum(ql,qu)
            direct[stage]={'Ridge':(pred,pred,np.abs(y-pred)),'CQR':(lo,hi,np.maximum.reduce([lo-y,y-hi,np.zeros(len(y))]))}
        samples.append({'case':name,'domain':'energy' if energy else 'mobility','fit':len(fit),'cal':len(cal),'test':len(test),'class_count':n,'target':t,'first_test':str(dates[test[0]].date()),'last_test':str(dates[test[-1]].date())})
        for level in [.9,.95]:
          for mode in ['static','adaptive']:
            qs=qseries(score,cal,test,level,mode);dqs={(stage,method):qseries(v[2],cal,test,level,mode) for stage,methods in direct.items() for method,v in methods.items()}
            for ix,i in enumerate(test):
                q=qs[ix];prefix=pre[i]/w[i];actual=y[i];date=str(dates[i].date())
                if np.isfinite(q):
                    L=np.maximum(0,pm[i]-q*tm[i]*ms);U=pm[i]+q*tm[i]*ms;aa=max(1,(1-q*ts)*tm[i]);bb=(1+q*ts)*tm[i]
                    def project(S):
                        # infeasible total is empty, not invalid numeric input
                        return None if bb<=0 or aa>bb else endpoints(L,U,aa,bb,{j:prefix[j] for j in S},1.,1)
                else:
                    def project(S):return (0.,1.)
                vv={S:project(S) for S in menus(n)}
                # nested all subset pairs, including the logically inferred final class.
                for S,v in vv.items():
                    if score[i]<=q:
                        assert v is not None and v[0]-1e-7<=actual<=v[1]+1e-7,(name,i,S,v,actual)
                        qa['score_containment_checks']+=1
                    for Q,u in vv.items():
                        if len(Q)==len(S)+1 and set(S)<set(Q):
                            if v is None:assert u is None
                            elif u is None:qa['nonempty_to_empty']+=1
                            else:
                                assert u[0]>=v[0]-1e-7 and u[1]<=v[1]+1e-7,(name,i,S,Q,v,u)
                            qa['nesting_checks']+=1
                opt=min((len(S) for S,v in vv.items() if decision(v,t)),default=-1)
                oracle.append((name,date,level,mode,opt))
                if ix in set(np.linspace(0,len(test)-1,4,dtype=int)) and np.isfinite(q) and aa<=bb and level==.9 and mode=='static':
                    # independent normalized LP with class and prefix allocation variables
                    for S,v in vv.items():
                        known={j:prefix[j] for j in S};N=2*n+1;E=[];f=[];A=[];b=[]
                        rr=np.zeros(N);rr[:n]=1;E.append(rr);f.append(1)
                        rr=np.zeros(N);rr[n:2*n]=1;rr[-1]=-1;E.append(rr);f.append(0)
                        for j in range(n):
                            rr=np.zeros(N);rr[n+j]=1;rr[j]=-1;A.append(rr);b.append(0)
                            for sign,mass in [(1,U[j]),(-1,L[j])]:
                                rr=np.zeros(N);rr[j]=sign;rr[-1]=-sign*mass;A.append(rr);b.append(0)
                            if j in known:
                                rr=np.zeros(N);rr[n+j]=1;rr[-1]=-known[j];E.append(rr);f.append(0)
                        c=np.zeros(N);c[1]=1;sol=[linprog(s*c,A_ub=A,b_ub=b,A_eq=E,b_eq=f,bounds=[(0,None)]*(2*n)+[(1/bb,1/aa)],method='highs') for s in [1,-1]]
                        assert (v is None)==(not sol[0].success)==(not sol[1].success)
                        if v is not None:
                            err=max(abs(v[j]-sol[j].x[1]) for j in [0,1]);assert err<1e-7;qa['max_endpoint_diff']=max(qa['max_endpoint_diff'],err);qa['real_lp_endpoints']+=2
                for method in ['Mass frontier','Ridge','CQR']:
                    history=[]
                    for stage,S in enumerate(stages):
                        if method=='Mass frontier':v=vv[S]
                        else:
                            l,h,_=direct[stage][method];r=dqs[(stage,method)][ix];v=(max(0,l[i]-r),min(1,h[i]+r))
                        st=measure(v,actual,t);history.append(st);rows.append((name,date,level,mode,method,stage,*st))
                        # policy at max measurement budget = stage; stop on first issue
                        j=next((j for j,h in enumerate(history) if h[0]),stage);res=history[j];seq.append((name,date,level,mode,method,stage,j,*res))
                        if method=='Mass frontier' and res[0]:
                            assert opt>=0 and opt<=j;qa['oracle_order_checks']+=1
        print(name,'fit/cal/test',len(fit),len(cal),len(test),'n',n,flush=True)
    cols=['case','date','level','mode','method','budget','action','wrong','covered','width','empty'];d=pd.DataFrame(rows,columns=cols);s=pd.DataFrame(seq,columns=cols[:6]+['queries']+cols[6:]);o=pd.DataFrame(oracle,columns=['case','date','level','mode','min_queries'])
    def summary(f,policy):
        keys=['case','level','mode','method','budget'];z=f.assign(issued=(f.action!=0).astype(int)).groupby(keys).agg(n=('action','size'),issued=('issued','sum'),wrong=('wrong','sum'),covered=('covered','sum'),width=('width','mean'),empty=('empty','sum')).reset_index()
        z['conditional_error']=z.wrong/z.issued.replace(0,np.nan);z['coverage']=z.covered/z.n
        if policy:z=z.merge(f.groupby(keys).queries.mean().reset_index(),on=keys)
        else:z['queries']=z.budget
        for dd in [.1,.25,.5]:
          for lam in [0,.01,.05]:z[f'loss_d{dd}_cost{lam}']=(z.wrong+dd*(z.n-z.issued))/z.n+lam*z.queries
        return z
    d.to_csv(out/'stage_rows.csv.gz',index=False);s.to_csv(out/'policy_rows.csv.gz',index=False);o.to_csv(out/'oracle_rows.csv.gz',index=False)
    summary(d,False).to_csv(out/'stage_summary.csv',index=False);summary(s,True).to_csv(out/'policy_summary.csv',index=False)
    o.groupby(['case','level','mode','min_queries']).size().rename('n').reset_index().to_csv(out/'oracle_summary.csv',index=False)
    (out/'samples.json').write_text(json.dumps(samples,indent=2));(out/'qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa),flush=True)
if __name__=='__main__':main()
