from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parents[1];O=R/'results'
files=[O/'r06_labelled_intervals.csv'];ext=O/'r06_temporal_labelled_intervals.csv'
if ext.exists():files.append(ext)
d=pd.concat([pd.read_csv(p) for p in files]);out=[];risk=[];paired=[];matched=[];rng=np.random.default_rng(20261225)
for (case,dom,contract,level),g in d.groupby(['case','domain','contract','level'],sort=False):
 ts=[.3,.4,.5] if dom=='energy' else [.65,.75,.85]
 for t in ts:
  rr={}
  for method,s in g.groupby('method',sort=False):
   s=s.sort_values('date').copy();N=len(s);covered=s.feasible&(s.lo<=s.truth+1e-7)&(s.hi>=s.truth-1e-7)
   above=s.feasible&(s.lo>=t+1e-7);below=s.feasible&(s.hi<t-1e-7);issue=above|below;wrong=issue&(above!=(s.truth>=t));ni=int(issue.sum());nw=int(wrong.sum());nf=int(s.feasible.sum())
   out.append(dict(case=case,domain=dom,contract=contract,level=level,threshold=t,method=method,n=N,above_truth=int((s.truth>=t).sum()),feasible=nf,covered=int(covered.sum()),covered_feasible=float(covered.sum()/nf) if nf else np.nan,avg_width=float((s.hi-s.lo).mean()),mae_pp=float(abs(s.truth-s.center).mean()*100),issued=ni,wrong=nw,conditional_error=nw/ni if ni else np.nan,**{f'cost_{c}':(nw+c*(N-ni))/N for c in [.1,.25,.5]}))
   s=s.assign(issued=issue,wrong=wrong,margin=np.maximum(s.lo-t,t-s.hi));rank=s[s.issued].sort_values(['margin','date'],ascending=[False,True]);rr[method]=(s,rank)
   if level==.9 and t==ts[1]:
    for k in range(1,len(rank)+1):risk.append(dict(case=case,contract=contract,method=method,issued=k,coverage=k/N,wrong=int(rank.wrong.iloc[:k].sum()),risk=float(rank.wrong.iloc[:k].mean())))
  for budget in sorted(set([int(.1*N),int(.25*N),int(.5*N),len(rr['Mass box'][1]),len(rr['Joint mass+HGB'][1])])):
   for meth,(_,rank) in rr.items():
    matched.append(dict(case=case,contract=contract,level=level,threshold=t,budget=budget,method=meth,available=budget>0 and len(rank)>=budget,wrong=int(rank.wrong.iloc[:budget].sum()) if budget>0 and len(rank)>=budget else np.nan))
  if level==.9 and t==ts[1]:
   for a,b in [('Joint mass+HGB','HGB'),('Mass box','CQR'),('Mass box','Mass point'),('Mass point','Ridge')]:
    sa,sb=rr[a][0],rr[b][0];assert list(sa.date)==list(sb.date)
    for metric,diff in [('cost_.25',(sa.wrong+.25*(~sa.issued)).to_numpy()-(sb.wrong+.25*(~sb.issued)).to_numpy()),('absolute_error_pp',(abs(sa.center-sa.truth)-abs(sb.center-sb.truth)).to_numpy()*100),('issue_rate',sa.issued.astype(int).to_numpy()-sb.issued.astype(int).to_numpy())]:
     N=len(diff);L=28 if dom=='energy' else 4;idx=((rng.integers(0,N,(2000,int(np.ceil(N/L))))[:,:,None]+np.arange(L))%N).reshape(2000,-1)[:,:N];lo,hi=np.quantile(diff[idx].mean(1),[.025,.975]);paired.append(dict(case=case,contract=contract,method=a,comparator=b,metric=metric,mean=diff.mean(),lo=lo,hi=hi))
S=pd.DataFrame(out);S.to_csv(O/'r06_labelled_summary.csv',index=False);pd.DataFrame(risk).to_csv(O/'r06_labelled_risk.csv',index=False);pd.DataFrame(paired).to_csv(O/'r06_labelled_paired.csv',index=False);pd.DataFrame(matched).to_csv(O/'r06_labelled_matched.csv',index=False)
print(S[(S.domain=='energy')&(S.level==.9)&(S.threshold==.4)][['case','contract','method','n','covered','mae_pp','issued','wrong','cost_0.25']].to_string(index=False))
