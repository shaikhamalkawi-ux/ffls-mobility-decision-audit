from operational_r07 import *
import sys
rng=np.random.default_rng(SEED)
checks={'closed_form_regret':0,'worst_loss':0,'decision':0,'lp_box_synthetic':0,'lp_box_real':0,'joint_containment':0,'maximum_lp_error':0.}
def reference_box(L,U,a,b):
 # independent linear-fractional normalized LP, z=1/T, p=positive share.
 a=max(a,EPS); b=min(b,float(U.sum()))
 if b<a or b<=0:return np.nan,np.nan
 # Better condition: scale all masses and T by a fixed typical magnitude.
 scale=max(float(U.max()),b,EPS);L=L/scale;U=U/scale;a=a/scale;b=b/scale
 if b<a:return np.nan,np.nan
 mat=np.array([[1,-U[0]],[-1,L[0]],[-1,-U[1]],[1,L[1]]])
 rhs=np.array([0,0,-1,1])
 vals=[]
 for sign in (1,-1):
  r=linprog([sign,0],A_ub=mat,b_ub=rhs,bounds=[(0,1),(1/b,1/a)],method='highs')
  if r.status==2:return np.nan,np.nan
  assert r.success,r.message
  vals.append(r.x[0])
 return vals[0],vals[1]
for i in range(2000):
 l,u=sorted(rng.uniform(0,1,2));d=rng.uniform(0,1)
 grid=np.linspace(l,u,101)
 mat=np.array([loss(p,d) for p in grid])
 baseline=mat.min(axis=1)[:,None]
 actual=(mat-baseline).max(axis=0)
 assert np.max(np.abs(actual-regrets(l,u,d)))<1e-11
 checks['closed_form_regret']+=3
 assert np.max(np.abs(mat.max(axis=0)-worst(l,u,d)))<1e-11;checks['worst_loss']+=3
 assert act(l,u,d) in [ACTIONS[x] for x in np.flatnonzero(actual<=actual.min()+1e-12)];checks['decision']+=1
for i in range(600):
 L=rng.uniform(.001,2,2);U=L+rng.uniform(0,4,2);a,b=sorted(rng.uniform(.1,8,2))
 z=proj(L,U,a,b);v=reference_box(L,U,a,b)
 assert np.isnan(z[0])==np.isnan(v[0])
 if np.isfinite(z[0]):
  err=float(np.max(np.abs(np.array(z)-v)));checks['maximum_lp_error']=max(checks['maximum_lp_error'],err);assert err<1e-6
 checks['lp_box_synthetic']+=1
for path in sorted(OUT.glob('*_boxes.csv.gz')):
 df=pd.read_csv(path)
 assert df.loc[df.joint_event,'lo'].le(df.loc[df.joint_event,'p']+1e-7).all()
 assert df.loc[df.joint_event,'hi'].ge(df.loc[df.joint_event,'p']-1e-7).all()
 checks['joint_containment']+=int(df.joint_event.sum())
 for _,r in df.sample(min(400,len(df)),random_state=SEED).iterrows():
  L=np.array([r.L_positive,r.L_negative]);U=np.array([r.U_positive,r.U_negative])
  v=reference_box(L,U,r.total_lower,r.total_upper)
  z=(r.lo,r.hi);assert np.isnan(z[0])==np.isnan(v[0])
  if np.isfinite(z[0]):
   err=float(np.max(np.abs(np.array(z)-v))); checks['maximum_lp_error']=max(checks['maximum_lp_error'],err);assert err<1e-6,(r.to_dict(),z,v)
  # Direct endpoint audit based on realized sampled interval.
  if np.isfinite(z[0]):
   l,u=z
   for d in DVAL:
    a=np.array([loss(l,d),loss(u,d)]);ref=(a-a.min(1)[:,None]).max(0)
    assert np.max(np.abs(regrets(l,u,d)-ref))<1e-11
    checks['decision']+=1
  checks['lp_box_real']+=1
# Confirm every realized contained-share minimax-regret decision satisfies the sharp bound.
checks['realized_regret_bound']=0
for path in sorted(OUT.glob('*_decisions.csv.gz')):
 df=pd.read_csv(path,usecols=['rule','covered','action','lo','hi','d','regret'])
 d=df[(df.rule=='regret')&df.covered]
 l=d.lo.to_numpy();u=d.hi.to_numpy();f=d.d.to_numpy()
 b0=np.maximum.reduce([np.zeros(len(d)),f-l,f+u-1])
 b1=np.maximum.reduce([np.zeros(len(d)),2*u-1,u-f])
 b2=np.maximum.reduce([np.zeros(len(d)),1-2*l,1-l-f])
 b=np.where(d.action=='D',b0,np.where(d.action=='-',b1,b2))
 assert np.all(d.regret.to_numpy()<=b+2e-7)
 # exact selected regret matches min across actions, up to roundoff/tie
 assert np.all(b<=np.minimum.reduce([b0,b1,b2])+1e-10)
 checks['realized_regret_bound']+=len(d)
(OUT/'math_checks.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(checks,indent=2))
