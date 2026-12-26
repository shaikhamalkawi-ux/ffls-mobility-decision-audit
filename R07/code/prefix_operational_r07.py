from operational_r07 import *
def run(source,near):
 gen=load_gen()
 if source=='NESO':data,_=neso_data();tasks={'volume':('vpos','vneg'),'cost':('cpos','cneg')}
 else:data,_=elexon_data();tasks={'volume':('vpos','vneg'),'accepted':('apos','aneg'),'exposure':('epos','eneg')}
 groups={k:g.sort_values('time') for k,g in data.groupby('date')}
 allres=[];meta=[]
 for target,task in tasks.items():
  target=target+'-2h' if near else target
  rows,_=prepare(groups,source,task,target,gen,near)
  dates=[r[0] for r in rows];p=np.array([r[4] for r in rows]);weight=np.array([r[5] for r in rows]);f,c,tests=splits(dates,source)
  if f.sum()<180 or c.sum()<90:continue
  pred=[]
  for r in rows:
   g=groups[r[0]];a=g[list(task)].to_numpy(float);cut=22 if near else 20;v=a[cut-4:cut].sum(0)
   if v.sum()<=EPS:v=a[:cut].sum(0)
   pred.append(float(v[0]/v.sum()) if v.sum()>EPS else float(p[f].mean()))
  pred=np.array(pred)
  for level in (.9,.95):
   q=splitrank(abs(p-pred)[c],level)
   meta.append({'source':source,'target':target,'level':level,'q':q,'fit':int(f.sum()),'cal':int(c.sum())})
   for test,mask in tests.items():
    for i in np.flatnonzero(mask):
     point=pred[i];lo=max(0,point-q);hi=min(1,point+q);rec={'source':source,'target':target,'contract':'Operations','test':test,'date':dates[i],'level':level,'method':'Prefix','p':float(p[i]),'point':float(point),'lo':float(lo),'hi':float(hi),'total':float(weight[i]),'joint_event':None}
     for d in DVAL:
      for rule in ('regret','worst','majority','point'):
       action=act(point,point,d,rule) if rule=='point' else act(lo,hi,d,rule)
       val=float(loss(p[i],d)[ACTIONS.index(action)])
       allres.append(dict(rec,d=d,rule=rule,action=action,issued=action!='D',wrong=(action=='+' and p[i]<.5-1e-12) or (action=='-' and p[i]>.5+1e-12),loss=val,regret=val-float(loss(p[i],d).min()),covered=bool(lo<=p[i]+1e-7 and hi>=p[i]-1e-7)))
  print('prefix',source,target,len(rows),flush=True)
 label=source+('_near' if near else '')+'_prefix'
 pd.DataFrame(allres).to_csv(OUT/f'{label}_decisions.csv.gz',index=False,compression={'method':'gzip','mtime':0})
 (OUT/f'{label}_metadata.json').write_text(json.dumps(meta,indent=2))
if __name__=='__main__':
 import sys
 for mode in (False,True):run(sys.argv[1],mode)
