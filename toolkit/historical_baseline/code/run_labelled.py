from run_r06 import *
def boxrange(L,U,a,b,j=1):
 # Collapse all non-target class intervals to an exactly attainable sum.
 Lx,Ly=L[j],L.sum()-L[j];Ux,Uy=U[j],U.sum()-U[j]
 a=max(a,L.sum());b=min(b,U.sum())
 if a>b+1e-9 or a<=0:return None
 # Exact clamped extremizers over total mass; require positive denominator.
 sl=np.clip(Lx+Uy,a,b);su=np.clip(Ux+Ly,a,b)
 lo=max(Lx/sl,1-Uy/sl);hi=min(Ux/su,1-Ly/su)
 if lo>hi+1e-8:raise RuntimeError(('box',lo,hi,L,U,a,b))
 return float(np.clip(lo,0,1)),float(np.clip(hi,0,1))
def hgb(loss='squared_error',quantile=None):
 kw={'loss':loss} if quantile is None else {'loss':loss,'quantile':quantile}
 return HistGradientBoostingRegressor(**kw,max_depth=3,max_iter=200,learning_rate=.05,l2_regularization=1.,early_stopping=False,random_state=SEED)
def run(name,group,meta):
 raw,dates,fit,cal,test=load_energy(name) if group=='energy' else load_mobility(name)
 cut=tuple(map(int,meta['selected'].strip('()').split(',')));d=data_for_partition(raw,cut,fit,dates)
 D,w,T,p,X=(d[k] for k in ['D','w','T','p','X']);M=d['mass'];early=D[:,:-1];n=M.shape[1]
 rows=[];md={}
 for contract,reveal in [('Target-labelled',[1]),('All-labelled',list(range(n)))]:
  known=np.zeros_like(M);known[:,reveal]=early[:,:,reveal].sum(1)
  # Only declared early class bins, no future information.
  xx=np.column_stack([X,(early[:,:,reveal]/w[:,None,None]).reshape(len(w),-1)])
  pred_mass=[]
  for j in range(n):
   f=hgb().fit(xx[fit],(M[fit,j]-known[fit,j])/w[fit])
   pred_mass.append(known[:,j]+w*np.maximum(0,f.predict(xx)))
  pm=np.array(pred_mass).T;T0=pm.sum(1);assert (T0>0).all()
  pmshare=pm[:,1]/T0
  pr=np.clip(ridge().fit(xx[fit],p[fit]).predict(xx),0,1)
  ph=np.clip(hgb().fit(xx[fit],p[fit]).predict(xx),0,1)
  pl=np.clip(hgb('quantile',.05).fit(xx[fit],p[fit]).predict(xx),0,1);pu=np.clip(hgb('quantile',.95).fit(xx[fit],p[fit]).predict(xx),0,1)
  qlo=np.minimum(pl,pu);qhi=np.maximum(pl,pu)
  ms=rms((M[fit]-pm[fit])/T0[fit,None],axis=0);ts=float(rms((T[fit]-T0[fit])/T0[fit]));hs=float(rms(p[fit]-ph[fit]))
  massscore=np.maximum(np.max(abs(M-pm)/T0[:,None]/ms,axis=1),abs(T-T0)/T0/ts);joint=np.maximum(massscore,abs(p-ph)/hs)
  scores={'Mass point':abs(p-pmshare),'Ridge':abs(p-pr),'HGB':abs(p-ph),'CQR':np.maximum.reduce([qlo-p,p-qhi,np.zeros(len(p))])}
  centers={'Mass point':pmshare,'Ridge':pr,'HGB':ph,'CQR':ph,'Mass box':pmshare,'Joint mass+HGB':ph}
  out={}
  for level in [.9,.95]:
   q=quant(massscore[cal],level);qh=quant(joint[cal],level);cs={k:quant(v[cal],level) for k,v in scores.items()}
   out[str(level)]={'mass_q':q,'hybrid_q':qh,'score_covered':int(sum(massscore[test]<=q)),'joint_covered':int(sum(joint[test]<=qh)),'quantiles':cs}
   for i in test:
    for meth in ['Mass point','Ridge','HGB','CQR']:
     z=cs[meth];v=(qlo[i]-z,qhi[i]+z) if meth=='CQR' else (centers[meth][i]-z,centers[meth][i]+z)
     rows.append((name,group,contract,str(dates[i].date()),level,meth,p[i],centers[meth][i],max(0,v[0]),min(1,v[1]),True,True))
    for meth,r,jointflag in [('Mass box',q,False),('Joint mass+HGB',qh,True)]:
     L=np.maximum(known[i],pm[i]-r*T0[i]*ms);U=pm[i]+r*T0[i]*ms
     a=max(w[i],T0[i]*(1-r*ts));b=T0[i]*(1+r*ts)
     v=boxrange(L,U,a,b)
     if v and jointflag:
      lo=max(v[0],0,ph[i]-r*hs);hi=min(v[1],1,ph[i]+r*hs)
      v=(lo,hi) if lo<=hi else None
     truth=(joint[i] if jointflag else massscore[i])<=r
     assert not truth or v and v[0]-1e-7<=p[i]<=v[1]+1e-7,(name,contract,i,v,p[i])
     rows.append((name,group,contract,str(dates[i].date()),level,meth,p[i],centers[meth][i],v[0] if v else np.nan,v[1] if v else np.nan,bool(v),truth))
  md[contract]={'mass_scales':ms.tolist(),'total_scale':ts,'HGB_scale':hs,'levels':out}
  print(name,contract,'q',out['0.9'],flush=True)
 return pd.DataFrame(rows,columns=['case','domain','contract','date','level','method','truth','center','lo','hi','feasible','joint_event']),md

def main():
 # Independent LP validation of closed-form n-class box projection using W-scaled variables.
 rng=np.random.default_rng(SEED);mx=0.;checks=0
 for n in [2,3,5,10]:
  for _ in range(50):
   L=rng.uniform(.01,3,n);U=L+rng.uniform(0,3,n);a=L.sum()+rng.random()*(U.sum()-L.sum());b=a+rng.random()*(U.sum()-a)
   # normalized class box l_j z <= p_j <= u_j z, sum p=1
   v=boxrange(L,U,a,b);E=np.r_[np.ones(n),0][None,:];I=[];h=[];c=np.zeros(n+1);c[1]=1
   for j in range(n):
    row=np.zeros(n+1);row[j]=1;row[-1]=-U[j];I.append(row);h.append(0.)
    row=np.zeros(n+1);row[j]=-1;row[-1]=L[j];I.append(row);h.append(0.)
   oo=[]
   for sg in [1,-1]:
    z=linprog(sg*c,A_ub=I,b_ub=h,A_eq=E,b_eq=[1.],bounds=[(0,1)]*n+[(1/b,1/a)],method='highs')
    assert z.success;oo.append(z.x[1])
   err=max(abs(v[i]-oo[i]) for i in [0,1]);mx=max(mx,err);assert err<1e-8;checks+=2
 qa={'independent_box_endpoint_checks':checks,'max_endpoint_difference':mx};(OUT/'r06_box_qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(qa,flush=True)
 allmd={};out=[]
 for group in ['energy','mobility']:
  metas=json.loads((OUT/f'r06_{group}_metadata.json').read_text())
  for meta in metas:
   name=meta['name'];df,md=run(name,group,meta);out.append(df);allmd[name]=md
   pd.concat(out).to_csv(OUT/'r06_labelled_intervals.csv',index=False);(OUT/'r06_labelled_metadata.json').write_text(json.dumps(allmd,indent=2)+'\n')
if __name__=='__main__':main()
