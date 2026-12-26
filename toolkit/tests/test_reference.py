"""Small independent deterministic verification; no historical/private records."""
import unittest,json
from pathlib import Path
from itertools import combinations
from ffls_frontier import certificate,trace
ROOT=Path(__file__).resolve().parents[1]
CASES=json.loads((ROOT/'examples/cases.json').read_text())
class TestReference(unittest.TestCase):
 def test_fixtures(self):
    # Independently derived stage decisions.
    want=[["defer","above","above"],["defer","below","below","below"],["defer","above","above","above"],["defer"]*4,["above","above"],["defer","infeasible","infeasible"]]
    for c,expected in zip(CASES,want):
      self.assertEqual([r['decision'] for r in trace(c)],expected,c['name'])
 def test_rescale(self):
    for c in CASES:
      for scale in [1e-9,1e9]:
        d=dict(c)
        for k in ('lower','upper','total','prefix'):d[k]=[scale*v for v in c[k]]
        d['prefix_total']=scale*c['prefix_total']
        for x,y in zip(trace(c),trace(d)):
          self.assertEqual(x['decision'],y['decision'])
          if x['lower'] is not None:
            self.assertAlmostEqual(x['lower'],y['lower'],places=12); self.assertAlmostEqual(x['upper'],y['upper'],places=12)
 def test_monotonic(self):
    for c in CASES:
      for x,y in zip(trace(c),trace(c)[1:]):
        if x['lower'] is not None and y['lower'] is not None:
          self.assertGreaterEqual(y['lower']+1e-12,x['lower']);self.assertLessEqual(y['upper']-1e-12,x['upper'])
 def test_boundary(self):
    self.assertEqual(certificate([1,1],[1,1],[2,2],0,{},0,.5).decision,"defer")
    self.assertEqual(certificate([1],[1],[1,1],0,{},0,.5).decision,"above")
    self.assertEqual(certificate([1,1],[2,2],[1,4],5,{},0,.5).decision,"infeasible")
    with self.assertRaises(ValueError):certificate([1],[0],[1,1],0,{},0,.5)
    with self.assertRaises(ValueError):certificate([0],[1],[0,1],0,{},0,.5)
 def test_lp_all_subsets(self):
    try:
      import numpy as np
      from scipy.optimize import linprog
    except ImportError:self.skipTest("optional independent oracle requires scipy and numpy")
    count=0;error=0.;nonempty=0;empty=0
    for c in CASES:
      L,U=c['lower'],c['upper'];a,b=c['total'];W=c['prefix_total'];n=len(L);h=c['target']
      for k in range(n+1):
       for S in combinations(range(n),k):
        obs={j:c['prefix'][j] for j in S}
        v=certificate(L,U,[a,b],W,obs,h,c['threshold'])
        # Charnes–Cooper: p_j = m_j / total, q_j = prefix_j / total, z = 1/total
        N=2*n+1;E=[];f=[];A=[];g=[]
        rr=np.zeros(N);rr[:n]=1;E.append(rr);f.append(1)
        rr=np.zeros(N);rr[n:2*n]=1;rr[-1]=-W;E.append(rr);f.append(0)
        for j in range(n):
          rr=np.zeros(N);rr[n+j]=1;rr[j]=-1;A.append(rr);g.append(0)
          for s,lim in [(1,U[j]),(-1,L[j])]:
            rr=np.zeros(N);rr[j]=s;rr[-1]=-s*lim;A.append(rr);g.append(0)
          if j in obs:
            rr=np.zeros(N);rr[n+j]=1;rr[-1]=-obs[j];E.append(rr);f.append(0)
        obj=np.zeros(N);obj[h]=1
        sols=[linprog(sign*obj,A_ub=A,b_ub=g,A_eq=E,b_eq=f,bounds=[(0,None)]*(2*n)+[(1/b,1/a)],method='highs') for sign in [1,-1]]
        self.assertEqual(v.lower is None,not sols[0].success);self.assertEqual(v.upper is None,not sols[1].success);count+=1
        if v.lower is not None:
          nonempty+=1;err=max(abs(v.lower-sols[0].x[h]),abs(v.upper-sols[1].x[h]));error=max(error,err);self.assertLess(err,1e-9)
        else:empty+=1
    print(f"Independent LP: {count} subset cases; {2*nonempty} finite endpoints; {empty} infeasible; max absolute error {error:.3g}")
if __name__=='__main__':unittest.main(verbosity=2)
