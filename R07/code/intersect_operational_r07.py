from operational_r07 import *
for f in sorted(OUT.glob('*_decisions.csv.gz')):
 if '_prefix_' in f.name or '_hybrid_' in f.name:continue
 d=pd.read_csv(f,dtype={'test':str},low_memory=False)
 p=d[(d.level==.95)&(d.d==.25)&(d.rule=='regret')&d.method.isin(['HGB','Mass box'])]
 key=['source','target','contract','test','date']
 a=p[p.method=='Mass box'][key+['p','total','lo','hi']].merge(p[p.method=='HGB'][key+['point','lo','hi']],on=key,suffixes=('_mass','_direct'),validate='one_to_one')
 out=[]
 for z in a.itertuples(index=False):
  lo=max(z.lo_mass,z.lo_direct) if np.isfinite(z.lo_mass+z.lo_direct) else np.nan;hi=min(z.hi_mass,z.hi_direct) if np.isfinite(z.hi_mass+z.hi_direct) else np.nan
  if not(np.isfinite(lo+hi) and lo<=hi):lo=hi=np.nan
  r={k:getattr(z,k) for k in key};r.update(level=.9,method='Hybrid 95+95',p=z.p,point=z.point,lo=lo,hi=hi,total=z.total,joint_event=None)
  for d in DVAL:
   for rule in ('regret','worst','majority','point'):
    action=act(z.point,z.point,d,rule) if rule=='point' else act(lo,hi,d,rule)
    val=float(loss(z.p,d)[ACTIONS.index(action)])
    out.append(dict(r,d=d,rule=rule,action=action,issued=action!='D',wrong=(action=='+' and z.p<.5-1e-12) or (action=='-' and z.p>.5+1e-12),loss=val,regret=val-float(loss(z.p,d).min()),covered=bool(np.isfinite(lo+hi) and lo<=z.p+1e-7 and hi>=z.p-1e-7)))
 outpath=f.with_name(f.name.replace('_decisions','_hybrid_decisions'))
 pd.DataFrame(out).to_csv(outpath,index=False,compression={'method':'gzip','mtime':0});print(outpath.name,len(out),flush=True)
