"""General finite-dimensional robust profile certificate. scipy/HiGHS LP."""
import numpy as np
from scipy.optimize import linprog
from scipy.linalg import null_space
from itertools import combinations

def tangent(n):return null_space(np.ones((1,n)))
def singular(Aobs):
 s=np.linalg.svd(Aobs@tangent(Aobs.shape[1]),compute_uv=False)
 return float(s[-1]) if Aobs.shape[0]>=Aobs.shape[1]-1 else 0.
def simplex_ls(A,r):
 # Exact face enumeration for small n (convex constrained least squares).
 # No post-hoc clipping of an unconstrained solution.
 n=A.shape[1]; best=None
 for k in range(1,n+1):
  for idx in combinations(range(n),k):
   B=A[:,idx]; q=np.full(k,1/k); V=tangent(k)
   if k>1:q=q+V@np.linalg.lstsq(B@V,r-B@q,rcond=None)[0]
   if q.min() < -1e-10:continue
   p=np.zeros(n);p[list(idx)]=np.maximum(q,0);p/=p.sum()
   err=np.linalg.norm(A@p-r)**2
   if best is None or err<best[0]:best=(err,p)
 assert best is not None
 return best[1]

def lp_problem(l,u,w,a,b,extra=None,known=None):
 # Scale reciprocal by W=sum(w), yielding v=W/T and exactly equivalent constraints.
 m,n=l.shape; W=np.sum(w); N=1+n+m*n; z=0; pidx=1+np.arange(n); qi=1+n+np.arange(m*n).reshape(m,n)
 if not (W>0 and b>=a>=W and np.isfinite(b)):return None
 E=[]; f=[]; I=[]; j=[]
 row=np.zeros(N);row[pidx]=1;E.append(row);f.append(1.)
 for c in range(n):
  row=np.zeros(N);row[pidx[c]]=-1;row[qi[:,c]]=1;E.append(row);f.append(0.)
 for i,wi in enumerate(w):
  row=np.zeros(N);row[qi[i]]=1;row[z]=-wi/W;E.append(row);f.append(0.)
 for (i,c),k in (known or {}).items():
  row=np.zeros(N);row[qi[i,c]]=1;row[z]=-k/W;E.append(row);f.append(0.)
 for i in range(m):
  for c in range(n):
   row=np.zeros(N);row[qi[i,c]]=1;row[pidx[c]]=-u[i,c];I.append(row);j.append(0.)
   row=np.zeros(N);row[qi[i,c]]=-1;row[pidx[c]]=l[i,c];I.append(row);j.append(0.)
 bounds=[(W/b,W/a)]+[(0.,1.)]*(N-1)
 if extra is not None:
  c,lo,hi=extra;bounds[1+c]=(max(0,lo),min(1,hi))
 return np.array(E),np.array(f),np.array(I),np.array(j),bounds,pidx

def projected_range(l,u,w,a,b,target=1,extra=None,known=None):
 prob=lp_problem(l,u,w,a,b,extra,known)
 if prob is None:return None
 E,f,I,j,bounds,pidx=prob;c=np.zeros(len(bounds));c[pidx[target]]=1
 vals=[]; witnesses=[]
 for sign in (1,-1):
  res=linprog(sign*c,A_ub=I,b_ub=j,A_eq=E,b_eq=f,bounds=bounds,method='highs')
  if not res.success:
   if res.status!=2:raise RuntimeError(str(res))
   if vals:raise RuntimeError('inconsistent feasibility')
   return None
  x=res.x; residual=max(np.max(np.abs(E@x-f)),np.max(I@x-j),max(max(lb-xi,xi-ub) for (lb,ub),xi in zip(bounds,x)))
  if residual>2e-7:raise RuntimeError(f'LP witness residual {residual}')
  vals.append(float(np.clip(x[pidx[target]],0,1)));witnesses.append(residual)
 assert vals[0]<=vals[1]+1e-7
 return vals[0],vals[1],max(witnesses)

def original_fractional_oracle(l,u,w,a,b,target=1,extra=None,iters=25,known=None):
 # Independent unnormalized feasibility oracle: class masses in units W,
 # no reciprocal or normalization; bisection uses linear p>=t/p<=t tests.
 m,n=l.shape; W=np.sum(w);N=n+m*n;p=np.arange(n); y=n+np.arange(m*n).reshape(m,n)
 E=[];f=[];I=[];j=[]
 for k in range(n):
  row=np.zeros(N);row[p[k]]=-1;row[y[:,k]]=1;E.append(row);f.append(0.)
 for i,wi in enumerate(w):
  row=np.zeros(N);row[y[i]]=1;E.append(row);f.append(wi/W)
 for (i,k),value in (known or {}).items():
  row=np.zeros(N);row[y[i,k]]=1;E.append(row);f.append(value/W)
 row=np.zeros(N);row[p]=1;I+=[row,-row];j += [b/W,-a/W]
 for i in range(m):
  for k in range(n):
   row=np.zeros(N);row[y[i,k]]=1;row[p[k]]=-u[i,k];I.append(row);j.append(0.)
   row=np.zeros(N);row[y[i,k]]=-1;row[p[k]]=l[i,k];I.append(row);j.append(0.)
 def ratio_row(k,t):
  row=np.zeros(N);row[p]=-t;row[p[k]]+=1;return row
 if extra:
  k,lo,hi=extra;I += [ratio_row(k,hi),-ratio_row(k,lo)];j += [0.,0.]
 def feas(row=None):
  # Minimize the threshold inequality over the unnormalized base polytope.
  obj=np.zeros(N) if row is None else row
  r=linprog(obj,A_ub=I,b_ub=j,A_eq=E,b_eq=f,bounds=(0,None),method='highs-ipm')
  if r.status not in [0,2]:raise RuntimeError(str(r))
  return r.success and (row is None or r.fun<=1e-9)
 if not feas():return None
 out=[]
 for sign in (1,-1):
  left,right=0.,1.
  for _ in range(iters):
   mid=(left+right)/2;ok=feas(sign*ratio_row(target,mid))
   if (sign==1 and ok) or (sign==-1 and not ok):right=mid
   else:left=mid
  out.append((left+right)/2)
 return out
