from certificate import *
from pathlib import Path
import json
rng=np.random.default_rng(20261225);checks=0;maxerr=0.;minslack=1.;counts={}
for n in [2,3,4,5]:
 for z in range(12):
  m=n+1;k=m-1
  D=rng.uniform(.1,10.,(m,n)); A=D/D.sum(0); p=D.sum(0)/D.sum();W=D.sum(1)[:k];T=D.sum()
  l=np.maximum(0,A-rng.uniform(0,.15,(m,n))); u=np.minimum(1,A+rng.uniform(0,.15,(m,n)))
  a=max(W.sum(),.9*T);b=1.1*T
  for extra,known in [(None,None),((1,max(0,p[1]-.06),min(1,p[1]+.06)),None),(None,{(0,1):D[0,1],(m-2,0):D[m-2,0]})]:
   v=projected_range(l,u,W,a,b,extra=extra,known=known);q=original_fractional_oracle(l,u,W,a,b,extra=extra,known=known)
   assert v and q and v[0]-1e-7 <= p[1] <= v[1]+1e-7
   err=max(abs(v[0]-q[0]),abs(v[1]-q[1]));maxerr=max(maxerr,err);assert err<3e-5
   checks+=3;counts[str(n)]=counts.get(str(n),0)+1
  B=A[:k];sig=singular(B);r=B@p+rng.normal(0,.01,k);ph=simplex_ls(B,r)
  assert np.linalg.norm(ph-p)<=np.linalg.norm(r-B@p)/sig+1e-8
  checks+=1
# Identity profile and exact total point; explicit infeasibility.
A=np.array([[.5,.1,.2],[.2,.7,.1],[.3,.2,.7]]);p=np.array([.2,.5,.3]);T=10.;w=T*(A@p)[:2];v=projected_range(A,A,w,T,T)
assert v and abs(v[0]-p[1])<1e-8 and abs(v[1]-p[1])<1e-8
assert projected_range(A,A,np.array([9.,.1]),10,10) is None
checks+=2
out={'seed':20261225,'assertion_groups':checks,'lp_oracle_cases_by_classes':counts,'maximum_endpoint_difference':maxerr,'exact_mass_point_and_infeasible':'pass'}
Path(__file__).resolve().parents[1].joinpath('results/r06_theorem_qa.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
