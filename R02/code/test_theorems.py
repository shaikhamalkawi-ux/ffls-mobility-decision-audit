"""Boundary checks independent of the stress grid."""
from audit_r02 import *
from random import Random
r=Random(20261225);checks=0
for typ,weeks,year in [('DC-workday',load(),2011),('Chicago-weekday',weekday_weeks('Chicago-weekday'),2018),('DC-weekday',weekday_weeks('DC-weekday'),2011)]:
 train=[w for w in weeks if w['year']==year];test=[w for w in weeks if w['year']==year+1];A,M0,N0=model(train)
 for w in test:
  b=w['b'];x=invsolve(A,b);T=sum(b)
  for s in SCALES:
   M=[scale(s,row)for row in M0];N=[scale(s,row)for row in N0];I=stress_interval(A,M,N,x)
   es={F(0),F(1),F(r.randrange(1001),1000)}
   if I is not None:
    l,u=I;es.update([l,u,(l+u)/2,max(F(0),l-F(1,10**6)),min(F(1),u+F(1,10**6))])
   for e in es:
    f=[solve(A,M,N,b,scale(e,b),scale(e,b),k)for k in (1,4)]
    assert all(z['valid']for z in f)==inside(e,I);checks+=1
    for z in f:
     _,m=bounds(z,T)
     if m:
      for p in m:
       q=[T*(1-p),T*p];assert sum(q)==T and all(l<=v<=u for l,v,u in zip(z['L'],q,z['U']));checks+=1
      assert decide(m,m[0],True)=='above'
      assert decide(m,m[1]+F(1,10**9),True)=='below';checks+=2
# Degenerate x component: zero coefficient spread permits nonnegative candidate,
# but an offset forcing nonzero left spread at zero center defeats admission.
A=[[F(3,4),F(1,4)],[F(1,4),F(3,4)]]
x=[F(0),F(4)]; b=mul(A,x);Z=[[F(0),F(0)],[F(0),F(0)]]
assert stress_interval(A,Z,Z,x)==(F(0),F(1,4)); checks+=1
M=[[F(0),F(1,8)],[F(0),F(0)]]
assert stress_interval(A,M,Z,x) is None;checks+=1
print('Analytic interval, boundary, mass-endpoint and tie checks:',checks)
