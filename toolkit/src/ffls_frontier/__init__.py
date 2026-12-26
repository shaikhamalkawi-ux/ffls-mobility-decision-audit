"""FFLS Information Sufficiency Frontier, v1.0.0; standard library only."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from itertools import combinations
from math import isfinite, fsum
from typing import Mapping, Sequence

__version__ = "1.0.0"

@dataclass(frozen=True)
class Certificate:
    lower: float | None
    upper: float | None
    decision: str
    reason: str

    def as_dict(self):
        return asdict(self)

def certificate(lower: Sequence[float], upper: Sequence[float], total: Sequence[float],
                prefix_total: float, observed: Mapping[int, float], target: int,
                threshold: float, margin: float = 1e-7) -> Certificate:
    """Sharp target share interval under a box, positive total band, and partial prefix.

    Index classes from zero. Inputs use common nonnegative units. Malformed input
    raises ValueError; empty support yields 'infeasible' (never a certificate).
    'above'/'below' use strict margins; 'defer' includes threshold contact.
    No statistical guarantee without a valid support for the unknown truth.
    """
    lo, hi = list(map(float, lower)), list(map(float, upper))
    n = len(lo)
    if not 1 <= n == len(hi) or len(total) != 2:
        raise ValueError("lower/upper must have equal positive length; total must be a pair")
    a,b = map(float,total); W=float(prefix_total); t=float(threshold); m=float(margin)
    if not isinstance(target,int) or not 0<=target<n:
        raise ValueError("target index outside class bounds")
    if not all(isfinite(x) for x in lo+hi+[a,b,W,t,m]) or any(x<0 for x in lo+hi) or not(0<a<=b and W>=0 and 0<=t<=1 and 0<=m<.5):
        raise ValueError("finite nonnegative bounds, 0 < total lower <= upper, threshold in [0,1], margin in [0,.5) required")
    obs = {}
    for j,v in observed.items():
        if not isinstance(j,int) or not 0<=j<n or not isfinite(float(v)) or float(v)<0:
            raise ValueError("invalid observed class index or amount")
        obs[j]=float(v)
    if any(x>y for x,y in zip(lo,hi)):
        raise ValueError("class lower exceeds upper")
    # Normalize to avoid units-dependent absolute tolerances. Underflow/overflow
    # at extreme scales is outside the numerical contract; ordinary IEEE doubles.
    scale=max([b,W]+hi+list(obs.values()))
    lo=[x/scale for x in lo];hi=[x/scale for x in hi]
    a,b,W=a/scale,b/scale,W/scale; obs={j:v/scale for j,v in obs.items()}
    def empty(reason):return Certificate(None,None,"infeasible",reason)
    # Conservative near-boundary treatment: strict feasibility comparisons.
    a=max(a,W)
    if a>b:return empty("prefix total exceeds total upper bound")
    residual=W-fsum(obs.values())
    tol=1e-12
    if residual < -tol:return empty("observed prefix exceeds its total")
    residual=max(0.,residual)
    for j,v in obs.items():lo[j]=max(lo[j],v)
    if any(x>y+tol for x,y in zip(lo,hi)):return empty("observed class exceeds its upper bound")
    lo=[min(x,y) for x,y in zip(lo,hi)]
    hidden=[j for j in range(n) if j not in obs]
    if residual>fsum(hi[j] for j in hidden)+tol:return empty("unallocated prefix exceeds hidden capacity")
    if target in obs:
        other=[j for j in range(n) if j!=target]
        l2=fsum(lo[j] for j in other if j in obs)+max(residual,fsum(lo[j] for j in hidden))
        u2=fsum(hi[j] for j in other); l1,u1=lo[target],hi[target]
    else:
        rest=[j for j in hidden if j!=target]; other=list(obs)+rest
        a=max(a,fsum(lo[j] for j in obs)+residual)
        l1=max(lo[target],residual-fsum(hi[j] for j in rest));u1=hi[target]
        l2=fsum(lo[j] for j in other);u2=fsum(hi[j] for j in other)
    if l1>u1+tol or l2>u2+tol:return empty("class capacity contradiction")
    l1,l2=min(l1,u1),min(l2,u2)
    aa,bb=max(a,l1+l2),min(b,u1+u2)
    if aa>bb+tol or aa<=0:return empty("no positive feasible total")
    aa=min(aa,bb)
    if aa<=0:return empty("positive normalized total below numerical range")
    clamp=lambda v:min(bb,max(aa,v))
    smin,smax=clamp(l1+u2),clamp(u1+l2)
    l=max(0.,min(1.,max(l1/smin,1-u2/smin)))
    u=max(0.,min(1.,min(u1/smax,1-l2/smax)))
    if l>u+1e-9:return empty("numerical inconsistency")
    if l>u:l,u=min(l,u),max(l,u)
    # A strict margin deliberately excludes equality and tiny numerical perturbations.
    d="above" if l>t+m else "below" if u<t-m else "defer"
    return Certificate(l,u,d,"conditional on feasible support")

def trace(case: dict) -> list[dict]:
    """Replay a *supplied* query order with provided prefix observations (not an optimized policy)."""
    L,U,T,W,h,t=(case[k] for k in ("lower","upper","total","prefix_total","target","threshold"))
    masses=case["prefix"]; order=case["query_order"]
    if len(masses)!=len(L) or any(not isfinite(float(v)) or float(v)<0 for v in masses):
        raise ValueError("prefix array must be finite, nonnegative and match classes")
    if abs(fsum(map(float,masses))-W)>1e-10*max(1e-100,abs(W),abs(fsum(map(float,masses)))):
        raise ValueError("full example prefix must sum to prefix_total")
    if len(set(order))!=len(order) or any(not isinstance(j,int) or not 0<=j<len(L) for j in order):
        raise ValueError("query order must have distinct valid indices")
    rows=[]; observed={}
    for stage in range(len(order)+1):
        if stage:observed[order[stage-1]]=masses[order[stage-1]]
        v=certificate(L,U,T,W,observed,h,t)
        rows.append({"stage":stage,"queried":list(observed),"observed":dict(observed),**v.as_dict()})
    return rows
