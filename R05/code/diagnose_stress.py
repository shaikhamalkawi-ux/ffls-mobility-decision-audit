"""Post-outcome diagnosis only: exact max feasible coefficient scale from fit profiles, no retuning."""
from forecast_r04 import *
import pandas as pd
meta=json.loads((OUT/'forecast_metadata.json').read_text());res=[]
for m in meta:
 if m['origin']!=m['target']:continue
 A=[[F(z)for z in row]for row in m['A']];M0=[[F(z)for z in row]for row in m['M0']];N0=[[F(z)for z in row]for row in m['N0']]
 x=invsolve(A,[F(1),F(m['rho'])]);assert min(x)>0
 p=invsolve(A,mul(M0,x));r=invsolve(A,mul(N0,x))
 C=max([F(0)]+[v/(k*xi)for k in (1,4)for xi,pi,ri in zip(x,p,r)for v in (pi,ri)])
 bs=[F(1)]+([1/C]if C>0 else [])+[1/(k*C-pi/xi)for k in (1,4)for xi,pi in zip(x,p)if k*C-pi/xi>0]
 cap=min(bs);rows=[]
 def bounds(s):
  return s*C,min([F(1)]+[(xi+s*pi)/(k*xi)for k in (1,4)for xi,pi in zip(x,p)])
 def interval(s):return stress_interval(A,[scale(s,row)for row in M0],[scale(s,row)for row in N0],x)
 for s in S:
  lo,hi=bounds(s);assert (interval(s) is not None)==(lo<=hi)
  rows.append(dict(s=str(s),epsilon_lower=str(lo),epsilon_upper=str(hi),lower=float(lo),upper=float(hi),feasible=lo<=hi))
 # independently check stress interval up to and at the sharp scale, and beyond if <=1.
 candidates=[F(0),cap/2,cap]+([min(F(1),cap+F(1,100000))]if cap<1 else [])
 for s in candidates:
  assert (interval(s)is not None)==(s<=cap)
 res.append(dict(origin=m['origin'],C=str(C),s_max=str(cap),s_max_float=float(cap),epsilon_at_cap=enc(bounds(cap)),physical_grid=rows,A_det=str(det(A)),condition_number_2=float(np.linalg.cond(np.array([[float(v)for v in row]for row in A])))))
d=pd.read_csv(OUT/'forecast_decisions.csv',low_memory=False)
x=d[(d.origin=='NYC')&(d.target=='NYC')&(d.method=='Pooled prior')&(d.nominal=='raw')]
dist={k:{str(label):int(n)for label,n in v.actual.value_counts().items()}for k,v in x.groupby('threshold')}
out=dict(note='Post-outcome diagnostic of fit-only constraints. No scale or threshold changed after NYC test.',origins=res,nyc_class_balance=dist,nyc_truth_min=float(min(map(F,x.truth))),nyc_truth_max=float(max(map(F,x.truth))))
(OUT/'forecast_stress_diagnostic.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
