"""Exact class-share projection on a box/total with known cumulative prefix masses.
No learning, I/O, or source-specific dependencies other than NumPy."""
import numpy as np
from itertools import combinations

def endpoints(L,U,a,b,k,W,target):
    """k: mapping from queried class index to its exact early mass.
    Total prefix W, all masses in consistent units. Return None for empty.
    Complete unknown prefix allocation is possible iff hidden classes' total
    mass is >= the unallocated prefix (and each queried class has enough total).
    """
    L=np.asarray(L,float).copy();U=np.asarray(U,float)
    if any(not np.isfinite(v) for v in [a,b,W]) or not np.all(np.isfinite(L)) or not np.all(np.isfinite(U)):
        raise ValueError("finite bounds required")
    if len(L)!=len(U) or not 0<=target<len(L) or (L<0).any() or W<0 or b<=0: raise ValueError("invalid support")
    if any(not 0<=j<len(L) or not np.isfinite(v) or v<0 for j,v in k.items()): raise ValueError("invalid known prefix")
    a=max(a,W);r=W-sum(k.values());tol=1e-10*max(1,W,b)
    if r < -tol:return None
    r=max(0.,r)
    for j,v in k.items():L[j]=max(L[j],v)
    if np.any(L>U+tol):return None
    L=np.minimum(L,U)
    H=[j for j in range(len(L)) if j not in k]
    if r>sum(U[j] for j in H)+tol:return None
    if target in k:
        others=[j for j in range(len(L)) if j!=target]
        lo2=sum(L[j] for j in others if j in k)+max(r,sum(L[j] for j in H))
        hi2=sum(U[j] for j in others)
        lo1=L[target];hi1=U[target]
    else:
        A=list(k);B=[j for j in H if j!=target]
        a=max(a,sum(L[j] for j in A)+r)
        lo1=max(L[target],r-sum(U[j] for j in B));hi1=U[target]
        lo2=sum(L[j] for j in A+B);hi2=sum(U[j] for j in A+B)
    if lo1>hi1+tol or lo2>hi2+tol:return None
    lo1=min(lo1,hi1);lo2=min(lo2,hi2)
    aa=max(a,lo1+lo2);bb=min(b,hi1+hi2)
    if aa>bb+tol or aa<=0:return None
    aa=min(aa,bb)
    smin=np.clip(lo1+hi2,aa,bb);smax=np.clip(hi1+lo2,aa,bb)
    lo=max(lo1/smin,1-hi2/smin);hi=min(hi1/smax,1-lo2/smax)
    if lo>hi+1e-8:raise AssertionError((lo,hi))
    return float(np.clip(lo,0,1)),float(np.clip(hi,0,1))

def decision(v,t,eps=1e-7):
    if v is None:return 0
    if v[0]>=t+eps:return 1
    if v[1]<=t-eps:return -1
    return 0

def menus(n):
    return [s for count in range(n) for s in combinations(range(n),count)]

def order(n,target=1):
    return (target,)+tuple(j for j in range(n) if j!=target)

def audit_minimum(project,prefix,t,target=1):
    """Minimum certificate count in a retrospective menu; NOT a policy."""
    for S in menus(len(prefix)):
        v=project({j:prefix[j] for j in S})
        if decision(v,t):return len(S)
    return None
