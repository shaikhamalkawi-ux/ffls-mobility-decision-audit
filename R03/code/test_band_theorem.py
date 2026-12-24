"""Independent exact property checks on arbitrary rectangles and total bands."""
from audit_r03 import *
from random import Random
r=Random(20261225);tests=Counter()
for _ in range(3000):
 L=[F(r.randrange(0,20),3)for _ in range(2)];U=[x+F(r.randrange(0,20),3)for x in L];sol={'valid':True,'L':L,'U':U}
 a=F(r.randrange(1,100),5);b=a+F(r.randrange(0,100),5)
 z=band_bounds(sol,a,b);assert z==vertex_oracle(sol,a,b);tests['arbitrary_vertex']+=1
 ts=[F(13,20),F(3,4),F(17,20)]
 if z:
  # Exact ties at the attained endpoints.
  ts += [x for x in z if 0<x<1]
  q=band_bounds(sol,a/2,b*2);assert q[0]<=z[0]<=z[1]<=q[1];tests['widening']+=1
 for t in ts:
  assert decide(z,t,True)==analytic_decide(sol,a,b,t);tests['breakpoint_and_tie']+=1
print(dict(tests),'total',sum(tests.values()))
