"""R07 new operational experiments. No earlier experiments rerun."""
import csv, datetime as dt, gzip, json, hashlib, math, pathlib, os
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from scipy.optimize import linprog

ROOT=pathlib.Path(__file__).resolve().parents[1]; RAW=ROOT/'operational/raw'; OUT=ROOT/'results_r07'; OUT.mkdir(exist_ok=True)
EPS=1e-9
SEED=20261226
DVAL=(.10,.25,.50)
ACTIONS=('D','-','+')
def loss(p,d):
 return np.array([d,p,1-p])
def regrets(l,u,d):
 return np.array([max(0,d-l,d+u-1),max(0,2*u-1,u-d),max(0,1-2*l,1-l-d)])
def worst(l,u,d):
 return np.array([d,u,1-l])
def choose(arr):
 m=np.min(arr);return ACTIONS[int(np.flatnonzero(arr<=m+1e-12)[0])]
def act(l,u,d,rule='regret'):
 if not np.isfinite(l+u):return 'D'
 if rule=='regret':return choose(regrets(l,u,d))
 if rule=='worst':return choose(worst(l,u,d))
 if rule=='point':return choose(loss(l,d))
 if rule=='majority':return '+' if l>.5+1e-7 else '-' if u<.5-1e-7 else 'D'
 raise ValueError(rule)
def proj(L,U,a,b):
 # zero total possible? sharp closure for nonzero feasible masses; use positive lower floor only if needed.
 jl=max(a,float(np.sum(L)),EPS); ju=min(b,float(np.sum(U)))
 if ju<jl:return np.nan,np.nan
 s1=np.clip(L[0]+U[1],jl,ju);s2=np.clip(U[0]+L[1],jl,ju)
 return float(np.clip(max(L[0]/s1,1-U[1]/s1),0,1)),float(np.clip(min(U[0]/s2,1-L[1]/s2),0,1))
def splitrank(x,level):
 k=math.ceil((len(x)+1)*level)
 return float(np.sort(x)[k-1]) if k<=len(x) else float('inf')
def parse_dates(s):
 return pd.to_datetime(s,format='mixed',dayfirst=True).dt.strftime('%Y-%m-%d')
def read_neso(kind):
 out=[]
 for f in sorted(RAW.glob(f'q1_{kind}_*.csv')):
  df=pd.read_csv(f);df['SETT_DATE']=parse_dates(df['SETT_DATE']);df['SETT_PERIOD']=pd.to_numeric(df['SETT_PERIOD'],errors='coerce')
  df['fiscal']=f.stem.split('fy')[-1]
  starts=pd.to_datetime(df['SETT_DATE']).dt.tz_localize('Europe/London').dt.tz_convert('UTC')
  df['time']=starts+pd.to_timedelta((df['SETT_PERIOD']-1)*30,unit='m')
  assert not df['time'].duplicated().any()
  out.append(df)
 d=pd.concat(out,ignore_index=True).sort_values('time');assert not d['time'].duplicated().any()
 return d
def jread(f):
 with gzip.open(f,'rb') as q:return json.load(q)
def neso_data():
 a=read_neso('vol');b=read_neso('cost')
 c=a.merge(b,on=['SETT_DATE','SETT_PERIOD','time','fiscal'],validate='one_to_one',suffixes=('','_cost'))
 c=c.rename(columns={'Energy Imbalance MWh':'niv','Energy Imbalance':'money'})
 c['vpos']=c.niv.clip(lower=0);c['vneg']=(-c.niv).clip(lower=0)
 c['cpos']=np.where(c.niv>0,c.money.abs(),0.);c['cneg']=np.where(c.niv<0,c.money.abs(),0.)
 # Zero-volume records cannot be attributed to either direction; report counts.
 c['zero_cost_unallocated']=(c.niv==0)&(c.money!=0)
 vcols=[x for x in a.columns if x.endswith(' MWh') and x!='Energy Imbalance MWh']
 c['otheraction']=c[vcols].abs().sum(axis=1,min_count=len(vcols))
 c['fiscal']=c['fiscal'].astype(str)
 c['date']=c.time.dt.strftime('%Y-%m-%d')
 return c,{'cost_rows':len(b),'volume_rows':len(a),'joined':len(c),'zero_volume_nonzero_cost':int(c.zero_cost_unallocated.sum())}
def elexon_data():
 rows=[]; mid=[]
 for f in sorted(RAW.glob('Elexon_DISEBSP_*.json.gz')):
  d=jread(f); rows.extend(d['data'])
 for f in sorted(RAW.glob('Elexon_MID_*.json.gz')):
  d=jread(f); mid.extend(d if isinstance(d,list) else d['data'])
 if not rows or not mid:return None,{}
 p=pd.DataFrame(rows)
 p['time']=pd.to_datetime(p.startTime,utc=True)
 # latest by source time; duplicate timestamp rows must be exact matching response or deterministic latest.
 p=p.sort_values('createdDateTime').drop_duplicates('time',keep='last')
 p=p.rename(columns={'netImbalanceVolume':'niv','systemBuyPrice':'buy','systemSellPrice':'sell','totalAcceptedOfferVolume':'offers','totalAcceptedBidVolume':'bids'})
 md=pd.DataFrame(mid);md['time']=pd.to_datetime(md.startTime,utc=True)
 md=md.drop_duplicates(['time','dataProvider','price','volume'])
 conflict=md.duplicated(['time','dataProvider'],keep=False)
 conflicted=set(md.loc[conflict,'time'])
 md=md[~md.time.isin(conflicted)]
 md=md[(md.volume>0)&np.isfinite(md.price)&np.isfinite(md.volume)].copy()
 md['weighted']=md.price*md.volume
 m=md.groupby('time')[['weighted','volume']].sum();m['index']=m.weighted/m.volume
 p=p.merge(m[['index']],how='left',left_on='time',right_index=True,validate='one_to_one')
 p['vpos']=p.niv.clip(lower=0);p['vneg']=(-p.niv).clip(lower=0)
 p['apos']=np.where(p.offers>=0,p.offers,np.nan);p['aneg']=np.where(p.bids<=0,-p.bids,np.nan)
 p['epos']=p.vpos*(p.buy-p['index']).abs();p['eneg']=p.vneg*(p.sell-p['index']).abs()
 p['date']=p.time.dt.strftime('%Y-%m-%d');p['fiscal']='elexon'
 p['otheraction']=p.apos+p.aneg
 stats={'price_rows_raw':len(rows),'unique_price_times':len(p),'mid_raw_rows':len(mid),'mid_conflict_times':len(conflicted),'mid_valid_price_times':int(p['index'].notna().sum()),'negative_offer_or_positive_bid_rows':int(((p.offers<0)|(p.bids>0)).sum()),'first_time':str(p.time.min()),'last_time':str(p.time.max())}
 return p,stats
def load_gen():
 a=pd.concat([pd.read_csv(ROOT/'data_r06/GB_hourly.csv'),pd.read_csv(ROOT/'data_r06/GB_2026_hourly.csv')])
 return {k:v.sort_values('hour')[['solar','wind','gas']].to_numpy(float) for k,v in a.groupby('date')}
def int_features(v,near=False):
 # 5x2-hour energy bins; generation values are MWh/h bins from R06.
 base=np.log1p(v[:10].reshape(5,2,3).sum(axis=1)).flatten()
 return np.r_[base,np.log1p(v[10])] if near else base
def prefix_features(g,source,task,near=False):
 # all source tasks: use the morning net volume and relevant class shares, plus action scale.
 a=g.iloc[:20]
 def blocks(k):return a[k].to_numpy(float).reshape(5,4).sum(axis=1)
 p,n=blocks('vpos'),blocks('vneg'); oth=blocks('otheraction')
 vals=list(np.log1p(np.r_[p,n,oth]))
 # prefix target information; magnitude for cost omitted because fiscal units conflict. Share scale-invariant.
 pp,nn=blocks(task[0]),blocks(task[1]); den=(pp+nn).sum()
 vals.extend(list(np.r_[pp,nn]/den) if den>EPS else [0.]*10)
 if source=='Elexon':
  vals.extend(list(np.log1p(np.r_[blocks('apos'),blocks('aneg')])))
 if near:
  recent=g.iloc[18:22]; vals.extend(np.log1p(recent[['vpos','vneg','otheraction']].to_numpy(float)).flatten())
  recent_m=recent[list(task)].to_numpy(float); d=g.iloc[:22][list(task)].to_numpy(float).sum()
  vals.extend((recent_m/d).flatten())
 return np.array(vals)
def prepare(data,source,task,target,gen,near=False):
 rows=[];bad=[]
 start='2021-01-01' if source=='NESO' else '2024-01-01'
 end='2026-12-15' if source=='NESO' else '2026-03-31'
 for ts in pd.date_range(start,end,freq='D'):
  date=ts.strftime('%Y-%m-%d')
  # grouped outside iteration
  g=data.get(date)
  why=None
  if g is None:why='missing date'
  elif len(g)!=48 or list(g.time)!=list(pd.date_range(date,periods=48,freq='30min',tz='UTC')):why='incomplete UTC grid'
  elif date not in gen or gen[date].shape!=(24,3) or not np.isfinite(gen[date][:11 if near else 10]).all():why='generation'
  elif source=='NESO' and target=='cost' and g.fiscal.nunique()!=1:why='mixed fiscal cost definitions'
  else:
   arr=g[list(task)+['vpos','vneg','otheraction']+(['apos','aneg'] if source=='Elexon' else [])].to_numpy(float)
   if not np.isfinite(arr).all() or (arr<0).any():why='missing/invalid class or action'
   else:
    p=g[list(task)].to_numpy(float);scale=p[:22 if near else 20].sum();future=p[24:28 if near else 48].sum(axis=0);total=future.sum()
    if scale<=EPS or total<=EPS:why='zero scale or target mass'
  if why:bad.append({'source':source,'target':target,'date':date,'reason':why});continue
  day=ts.dayofyear
  x0=np.r_[int_features(gen[date],near),np.sin(day*2*np.pi/365.25),np.cos(day*2*np.pi/365.25),np.sin(ts.dayofweek*2*np.pi/7),np.cos(ts.dayofweek*2*np.pi/7)]
  x1=prefix_features(g,source,task,near)
  if not np.isfinite(x1).all():bad.append({'source':source,'target':target,'date':date,'reason':'invalid prefix'});continue
  rows.append((date,x0,np.r_[x0,x1],future/scale,float(future[0]/total),float(total)))
 return rows,bad
def hgb(quantile=None):
 args=dict(max_depth=3,max_iter=200,learning_rate=.05,l2_regularization=1,early_stopping=False,random_state=SEED)
 return HistGradientBoostingRegressor(**args) if quantile is None else HistGradientBoostingRegressor(loss='quantile',quantile=quantile,**args)
def splits(dates,source):
 dates=np.asarray(dates)
 if source=='NESO':return (dates<'2023-01-01',(dates>='2023-01-01')&(dates<'2024-01-01'),{'2024-25':(dates>='2024-01-01')&(dates<'2026-01-01'),'2026':dates>='2026-01-01'})
 return (dates<'2025-01-01',(dates>='2025-01-01')&(dates<'2025-07-01'),{'2025-H2':(dates>='2025-07-01')&(dates<'2026-01-01'),'2026-Q1':dates>='2026-01-01'})
def fit_case(rows,source,target,contract):
 dates=[r[0] for r in rows]; X=np.array([r[1 if contract=='Generation' else 2] for r in rows]);Y=np.array([r[3] for r in rows]);p=np.array([r[4] for r in rows]);tot=np.array([r[5] for r in rows])
 f,c,tests=splits(dates,source)
 if f.sum()<180 or c.sum()<90 or max(v.sum() for v in tests.values())<90:
  return [],[],{'source':source,'target':target,'contract':contract,'status':'insufficient','fit':int(f.sum()),'cal':int(c.sum()),'tests':{k:int(v.sum()) for k,v in tests.items()}}
 meta={'source':source,'target':target,'contract':contract,'status':'fit','fit':int(f.sum()),'cal':int(c.sum()),'tests':{k:int(v.sum()) for k,v in tests.items()},'levels':{}}
 reg=lambda model:np.clip(model.fit(X[f],p[f]).predict(X),0,1)
 ridge=reg(make_pipeline(StandardScaler(),Ridge(alpha=1)))
 boost=reg(hgb());prior=np.full(len(p),float(p[f].mean()))
 qlo=reg(hgb(.05));qhi=reg(hgb(.95));a0=np.minimum(qlo,qhi);b0=np.maximum(qlo,qhi)
 mh=[]
 for j in range(2):
  m=hgb().fit(X[f],np.log1p(Y[f,j]));mh.append(np.expm1(m.predict(X)).clip(min=0))
 mh=np.array(mh).T; t=np.maximum(mh.sum(1),1e-6); mpoint=np.where(mh.sum(1)>EPS,mh[:,0]/t,.5)
 # relative-class error, fit-only positive floors
 err=(Y-mh)/t[:,None];terr=(Y.sum(1)-mh.sum(1))/t
 sig=np.maximum(np.sqrt(np.mean(err[f]**2,axis=0)),.01);st=max(float(np.sqrt(np.mean(terr[f]**2))),.01)
 score=np.maximum(np.max(np.abs(err)/sig,axis=1),np.abs(terr)/st)
 scores={'Prior':np.abs(p-prior),'Ridge':np.abs(p-ridge),'HGB':np.abs(p-boost),'Mass point':np.abs(p-mpoint),'CQR':np.maximum.reduce([a0-p,p-b0,np.zeros(len(p))])}
 result=[];events=[]
 for level in (.9,.95):
  q=splitrank(score[c],level);quo={k:splitrank(v[c],level) for k,v in scores.items()}
  L=np.maximum(0,mh-q*t[:,None]*sig);U=mh+q*t[:,None]*sig
  a=np.maximum(0,mh.sum(1)-q*t*st);b=mh.sum(1)+q*t*st
  box=np.array([proj(L[i],U[i],a[i],b[i]) for i in range(len(p))])
  covered=(box[:,0]<=p+1e-7)&(box[:,1]>=p-1e-7)
  assert np.all(covered[score<=q+1e-10])
  meth={'Mass box':(mpoint,box[:,0],box[:,1])}
  for k,pred in [('Prior',prior),('Ridge',ridge),('HGB',boost),('Mass point',mpoint)]:
   meth[k]=(pred,np.clip(pred-quo[k],0,1),np.clip(pred+quo[k],0,1))
  meth['CQR']=((a0+b0)/2,np.clip(a0-quo['CQR'],0,1),np.clip(b0+quo['CQR'],0,1))
  meta['levels'][str(level)]={'joint_q':q,'scales':sig.tolist(),'total_scale':st,'direct_q':quo}
  for test,mask in tests.items():
   if not mask.any():continue
   for i in np.flatnonzero(mask):
    for name,(point,lo,hi) in meth.items():
     rec={'source':source,'target':target,'contract':contract,'test':test,'date':dates[i],'level':level,'method':name,'p':float(p[i]),'point':float(point[i]),'lo':float(lo[i]),'hi':float(hi[i]),'total':float(tot[i]),'joint_event':bool(score[i]<=q) if name=='Mass box' else None}
     for d in DVAL:
      for rule in ('regret','worst','majority','point'):
       if rule=='point':
        # point mode same predicted point; no guarantee.
        action=act(point[i],point[i],d,rule)
       else:action=act(lo[i],hi[i],d,rule)
       val=float(loss(p[i],d)[ACTIONS.index(action)])
       out=dict(rec,d=d,rule=rule,action=action,issued=action!='D',wrong=(action=='+' and p[i]<.5-1e-12) or (action=='-' and p[i]>.5+1e-12),loss=val,regret=val-float(loss(p[i],d).min()),covered=bool(np.isfinite(lo[i]+hi[i]) and lo[i]<=p[i]+1e-7 and hi[i]>=p[i]-1e-7))
       result.append(out)
    events.append({'source':source,'target':target,'contract':contract,'test':test,'date':dates[i],'level':level,'L_positive':L[i,0],'L_negative':L[i,1],'U_positive':U[i,0],'U_negative':U[i,1],'total_lower':a[i],'total_upper':b[i],'p':p[i],'lo':box[i,0],'hi':box[i,1],'joint_event':bool(score[i]<=q)})
 return result,events,meta

def main(source,near=False):
 gen=load_gen()
 if source=='NESO':data,audit=neso_data();tasks={'volume':('vpos','vneg'),'cost':('cpos','cneg')}
 else:data,audit=elexon_data();tasks={'volume':('vpos','vneg'),'accepted':('apos','aneg'),'exposure':('epos','eneg')}
 if data is None:return
 grouped={k:g.sort_values('time') for k,g in data.groupby('date')}
 allres=[];allboxes=[];allmeta=[];allbad=[]
 for target,task in tasks.items():
  target=target+'-2h' if near else target
  rows,bad=prepare(grouped,source,task,target,gen,near);allbad.extend(bad)
  print(source,target,'eligible',len(rows),'exclusions',len(bad),flush=True)
  for contract in ('Generation','Operations'):
   res,ev,meta=fit_case(rows,source,target,contract)
   allmeta.append(meta);allres.extend(res);allboxes.extend(ev)
   print(source,target,contract,meta['status'],meta['fit'],meta['cal'],meta['tests'],flush=True)
 # source join includes common UTC and sign orientation without forcing equality.
 if source=='Elexon' and not near:
  ns,_=neso_data();join=ns[['time','niv']].merge(data[['time','niv']],on='time',suffixes=('_neso','_elexon'))
  join=join[np.isfinite(join.niv_neso)&np.isfinite(join.niv_elexon)]
  audit['overlap']={'half_hours':len(join),'pearson':float(join[['niv_neso','niv_elexon']].corr().iloc[0,1]),'equal_sign':float((np.sign(join.niv_neso)==np.sign(join.niv_elexon)).mean()),'reversed_sign':float((np.sign(join.niv_neso)==-np.sign(join.niv_elexon)).mean())}
  # Explicit pilot January evidence, including actual acceptance segments and signed stack prices.
  p=join[(join.time>='2024-01-01')&(join.time<'2024-02-01')]
  audit['pilot']={'half_hours':len(p),'equal_sign':float((np.sign(p.niv_neso)==np.sign(p.niv_elexon)).mean()),'acceptance_segment_rows':len(jread(RAW/'Elexon_BOALF_2024-01-01_pilot.json.gz')),'accepted_bid_volume_rows':len(jread(RAW/'Elexon_BidVolumes_2024-01-01.json.gz')['data']),'accepted_offer_volume_rows':len(jread(RAW/'Elexon_OfferVolumes_2024-01-01.json.gz')['data']),'priced_bid_stack_rows':len(jread(RAW/'Elexon_BidStack_2024-01-01_SP25.json.gz')['data']),'priced_offer_stack_rows':len(jread(RAW/'Elexon_OfferStack_2024-01-01_SP25.json.gz')['data'])}
 label=source+'_near' if near else source
 (OUT/f'{label}_metadata.json').write_text(json.dumps({'audit':audit,'fits':allmeta},indent=2))
 pd.DataFrame(allbad).to_csv(OUT/f'{label}_exclusions.csv',index=False)
 pd.DataFrame(allres).to_csv(OUT/f'{label}_decisions.csv.gz',index=False,compression={'method':'gzip','mtime':0})
 pd.DataFrame(allboxes).to_csv(OUT/f'{label}_boxes.csv.gz',index=False,compression={'method':'gzip','mtime':0})
 print('records',len(allres),'box witnesses',len(allboxes),flush=True)
if __name__=='__main__':
 import sys
 main(sys.argv[1],len(sys.argv)>2 and sys.argv[2]=='near')
