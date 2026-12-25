"""Independent rational geometry cases; not fitted to observed outcomes."""
from forecast_r04 import *
import random
from collections import Counter
rng=random.Random(20261225);qa=Counter()
for _ in range(5000):
 L=[F(rng.randrange(0,6))for j in range(2)];U=[L[j]+rng.randrange(0,7)for j in (0,1)]
 if sum(U)==0:continue
 T=F(rng.randrange(max(1,int(sum(L))),int(sum(U))+1));W=F(rng.randrange(1,int(T)+1))
 c={'valid':True,'L':L,'U':U}
 v=band_bounds(c,T,T);assert v==vertex_oracle(c,T,T);qa['exact_slice']+=1
 for t in [F(1,4),F(1,2),F(3,4),F(2,3)]:
  d=verdict(v,t,True);q,att=critical(c,T,W,t,d)
  if d=='defer':assert q is None;qa['initial_defer']+=1;continue
  if q is None:
   large=vertex_oracle(c,W,max(sum(U),T));assert verdict(large,t,True)==d;qa['infinite_margin']+=1
  else:
   v0=vertex_oracle(c,*total_interval(W,T,q));assert (verdict(v0,t,True)=='defer')==att;qa['critical_tie']+=1
   if q>0:assert verdict(vertex_oracle(c,*total_interval(W,T,q/2)),t,True)==d;qa['below_critical']+=1
   assert verdict(vertex_oracle(c,*total_interval(W,T,q+F(1,10000))),t,True)=='defer';qa['above_critical']+=1
 for j in range(3):
  l=[F(rng.randrange(11),10)for _ in range(2)];u=[F(rng.randrange(int(10*x),11),10)for x in l]
  lo=F(rng.randrange(11),10);hi=F(rng.randrange(int(lo*10),11),10)
  assert interval_affine(lo,hi,l,u)==affine_oracle(lo,hi,l,u);qa['profile']+=1
assert band_bounds({'valid':True,'L':[F(0),F(0)],'U':[F(0),F(0)]},F(0),F(0))is None;qa['zero_total']+=1
print(dict(qa),'total',sum(qa.values()))
