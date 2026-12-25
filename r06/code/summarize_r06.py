from pathlib import Path
import pandas as pd,numpy as np,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results'
df=pd.concat([pd.read_csv(OUT/f'r06_{g}_intervals.csv') for g in ['energy','mobility','temporal']],ignore_index=True)
df['covered']=df.feasible & (df.lo<=df.truth+1e-7) & (df.hi>=df.truth-1e-7)
df['width']=df.hi-df.lo
rec=[];matched=[];risk=[];paired=[]
rng=np.random.default_rng(20261225)
for (case,domain,level),g in df.groupby(['case','domain','level'],sort=False):
 thresholds=[.3,.4,.5] if domain=='energy' else [.65,.75,.85]
 for t in thresholds:
  rr={}
  for method,s in g.groupby('method',sort=False):
   s=s.sort_values('date').copy();N=len(s);actual=s.truth.to_numpy()>=t
   # Numerical fail-closed 1e-7 margin for both inclusive and strict branches.
   above=s.feasible & (s.lo>=t+1e-7);below=s.feasible & (s.hi<t-1e-7);issued=above|below;wrong=issued & (above.to_numpy()!=actual)
   margin=np.maximum(s.lo-t,t-s.hi);s=s.assign(issued=issued,wrong=wrong,margin=margin)
   ni=int(issued.sum());nw=int(wrong.sum());nf=int(s.feasible.sum())
   rec.append(dict(case=case,domain=domain,level=level,threshold=t,method=method,n=N,above_truth=int(actual.sum()),feasible=nf,covered=int(s.covered.sum()),covered_feasible=int(s.covered.sum())/nf if nf else np.nan,avg_width=float(s.width.mean()),mae_pp=float(np.mean(np.abs(s.center-s.truth))*100),issued=ni,wrong=nw,conditional_error=nw/ni if ni else np.nan,**{f'cost_{c}':(nw+c*(N-ni))/N for c in [.1,.25,.5]}))
   r=s[s.issued].sort_values(['margin','date'],ascending=[False,True])
   rr[method]=(s,r)
   if level==.90 and t==thresholds[1]:
    for k in range(1,len(r)+1):
     risk.append(dict(case=case,method=method,issued=k,coverage=k/N,wrong=int(r.wrong.iloc[:k].sum()),risk=float(r.wrong.iloc[:k].mean())))
  for base in ['Profile LP','Hybrid LP','HGB','Ridge']:
   if base not in rr:continue
   for budget in [int(.1*N),int(.25*N),int(.5*N),len(rr[base][1])]:
    for method,(s,r) in rr.items():
     matched.append(dict(case=case,level=level,threshold=t,budget_source=base,budget=budget,method=method,available=budget>0 and len(r)>=budget,wrong=int(r.wrong.iloc[:budget].sum()) if budget>0 and len(r)>=budget else np.nan))
  if level==.90 and t==thresholds[1]:
   for a,b in [('Hybrid LP','HGB'),('Profile LP','Ridge'),('Simplex LS','Fixed LS'),('HGB','Ridge')]:
    sa,sb=rr[a][0],rr[b][0];assert list(sa.date)==list(sb.date)
    for what,d in [('cost_.25',(sa.wrong+.25*(~sa.issued)).to_numpy()-(sb.wrong+.25*(~sb.issued)).to_numpy()),('absolute_error_pp',(abs(sa.center-sa.truth)-abs(sb.center-sb.truth)).to_numpy()*100),('issue_rate',sa.issued.astype(int).to_numpy()-sb.issued.astype(int).to_numpy())]:
     N=len(d);L=28 if domain=='energy' else 4;starts=rng.integers(0,N,(2000,int(np.ceil(N/L))));idx=((starts[:,:,None]+np.arange(L))%N).reshape(2000,-1)[:,:N];boot=d[idx].mean(1);lo,hi=np.quantile(boot,[.025,.975]);paired.append(dict(case=case,method=a,comparator=b,metric=what,mean=float(d.mean()),lo=float(lo),hi=float(hi),block=L))
S=pd.DataFrame(rec);S.to_csv(OUT/'r06_summary.csv',index=False);pd.DataFrame(matched).drop_duplicates().to_csv(OUT/'r06_matched.csv',index=False);pd.DataFrame(risk).to_csv(OUT/'r06_risk_coverage.csv',index=False);pd.DataFrame(paired).to_csv(OUT/'r06_paired.csv',index=False)
for dom,thr in [('energy',.4),('mobility',.75)]:
 p=S[(S.domain==dom)&(S.level==.90)&(S.threshold==thr)]
 print(p[['case','method','n','above_truth','feasible','covered','mae_pp','issued','wrong','cost_0.25']].to_string(index=False),flush=True)
