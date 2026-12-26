"""Independent LP tests for exact endpoints and inconsistent observations."""
import numpy as np,json
from scipy.optimize import linprog
from information_frontier import endpoints,decision
rng=np.random.default_rng(20261227);passed=0;empty=0;err=0
for i in range(600):
 n=int(rng.integers(2,9));x=rng.uniform(.01,4,n);p=x*rng.uniform(0,1,n);W=p.sum();L=x*rng.uniform(0,1,n);U=x+rng.uniform(0,2,n);a=max(W,x.sum()-rng.random()*2);b=x.sum()+rng.random()*2;h=int(rng.integers(n));S=sorted(rng.choice(n,size=int(rng.integers(0,n+1)),replace=False));k={j:p[j] for j in S}
 if i%5==0 and S:k[S[0]]=W+1
 elif i%7==0:b=max(.001,a/2)
 v=endpoints(L,U,a,b,k,W,h)
 if a>b:
  assert v is None;empty+=1;continue
 N=2*n+1;E=[];f=[];A=[];g=[]
 rr=np.zeros(N);rr[:n]=1;E.append(rr);f.append(1)
 rr=np.zeros(N);rr[n:2*n]=1;rr[-1]=-W;E.append(rr);f.append(0)
 for j in range(n):
  rr=np.zeros(N);rr[n+j]=1;rr[j]=-1;A.append(rr);g.append(0)
  for s,m in [(1,U[j]),(-1,L[j])]:
   rr=np.zeros(N);rr[j]=s;rr[-1]=-s*m;A.append(rr);g.append(0)
  if j in k:
   rr=np.zeros(N);rr[n+j]=1;rr[-1]=-k[j];E.append(rr);f.append(0)
 c=np.zeros(N);c[h]=1;sol=[linprog(s*c,A_ub=A,b_ub=g,A_eq=E,b_eq=f,bounds=[(0,None)]*(2*n)+[(1/b,1/a)],method='highs') for s in [1,-1]]
 assert (v is None)==(not sol[0].success)==(not sol[1].success),(i,v,sol[0].message)
 if v is None:empty+=1
 else:
  e=max(abs(v[j]-sol[j].x[h]) for j in [0,1]);assert e<1e-7;err=max(err,e);passed+=2
print(json.dumps({'synthetic_cases':600,'feasible_endpoint_comparisons':passed,'empty_cases':empty,'max_abs_difference':err},indent=2))
