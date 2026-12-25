"""Chronological, fit-only conditioning selection and calibrated robust certificates."""
import argparse,json,math,hashlib
from pathlib import Path
from itertools import combinations
import pandas as pd,numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from certificate import *
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data_r06';OUT=ROOT/'results'
SEED=20261225
def load_energy(name):
 f=pd.read_csv(DATA/f'{name}_hourly.csv') if name!='GB-2026' else pd.concat([pd.read_csv(DATA/'GB_hourly.csv'),pd.read_csv(DATA/'GB_2026_hourly.csv')]); date=pd.to_datetime(f.date.unique());arr=f[['solar','wind','gas']].to_numpy().reshape(-1,24,3)
 return arr,date,np.flatnonzero(date.year<=2022),np.flatnonzero(date.year==2023),np.flatnonzero(date.year>=2024) if name!='GB-2026' else np.flatnonzero(date.year==2026)
def load_mobility(name):
 d=DATA/'mobility'
 specs={'DC':(['day.csv'],['dteday','casual','registered']), 'Chicago-old':(['divvy_daily_study.csv'],['date','customer','subscriber']), 'Boston-old':(['boston_daily_study.csv'],['date','customer','subscriber']), 'NYC':(['nyc_2022_daily.csv','nyc_2023_daily.csv'],['date','customer','subscriber']), 'Philadelphia':(['indego_daily_study.csv'],['date','short','long']), 'Chicago-2025':(['divvy_2024_daily.csv','divvy_2025_daily.csv'],['date','customer','subscriber']), 'Boston-2025':(['bluebikes_2024_daily.csv','bluebikes_2025_daily.csv'],['date','customer','subscriber'])}
 fs,cols=specs[name];f=pd.concat([pd.read_csv(d/x,usecols=cols) for x in fs]);f=f.rename(columns=dict(zip(cols,['date','c0','c1'])));f.date=pd.to_datetime(f.date);f=f.set_index('date').sort_index()
 arr=[]; dates=[]
 for start in f.index[f.index.dayofweek==0]:
  dr=pd.date_range(start,periods=7)
  if dr[-1].year!=start.year or not all(dr.isin(f.index)):continue
  g=f.loc[dr,['c0','c1']].to_numpy(float)
  if not np.isfinite(g).all() or (g<0).any() or (g.sum(0)<=0).any() or (g[:5].sum()<=0) or (g[5:].sum()<=0):continue
  arr.append(g);dates.append(start)
 dates=pd.DatetimeIndex(dates);first=np.flatnonzero(dates.year==dates.year.min())
 if name=='Philadelphia':
  fit=first;cal=np.flatnonzero(dates.year==2024);test=np.flatnonzero(dates.year==2025)
 else:fit=first[:26];cal=first[26:];test=np.flatnonzero(dates.year>dates.year.min())
 return np.array(arr),dates,fit,cal,test

def data_for_partition(raw,cut,fit,dates):
 stops=[0,*cut,raw.shape[1]];D=np.stack([raw[:,stops[i]:stops[i+1]].sum(1) for i in range(len(stops)-1)],axis=1)
 # last row is future; normalize all to MWh/count mass
 mass=D.sum(1);T=mass.sum(1);p=mass[:,1]/T;P=D/mass[:,None,:]; W=D[:,:-1].sum(2);w=W.sum(1)
 A=D[fit].sum(0)/mass[fit].sum(0)[None,:]; B=A[:-1]; sig=singular(B)
 yr=2*np.pi*(dates.dayofyear.to_numpy()-1)/365.25
 X=np.column_stack([np.log(w), W[:,:-1]/w[:,None],np.sin(yr),np.cos(yr)])
 return dict(D=D,mass=mass,T=T,p=p,P=P,W=W,w=w,A=A,B=B,sig=sig,X=X)
def rms(a,axis=None):return np.maximum(np.sqrt(np.mean(a*a,axis=axis)),.01)
def quant(v,level):
 k=math.ceil((len(v)+1)*level-1e-10)
 return float(np.sort(v)[k-1]) if k<=len(v) else float('inf')
def ridge():return make_pipeline(StandardScaler(),Ridge(alpha=1.0))
def forecast_total(d,fit):
 w,T,X=d['w'],d['T'],d['X'];ratio=(T-w)/w;lo,hi=ratio[fit].min(),ratio[fit].max();model=ridge().fit(X[fit],np.log(np.maximum(ratio[fit],1e-10)))
 return w*(1+np.clip(np.exp(model.predict(X)),lo,hi))
def simplex_preds(d,t0):
 B,W=d['B'],d['W']
 return np.array([simplex_ls(B,row/tt)[1] for row,tt in zip(W,t0)])
def eval_case(name,group):
 energy=group=='energy'
 raw,dates,fit,cal,test=load_energy(name) if energy else load_mobility(name)
 cuts=sorted(combinations([2,4,6,8,10] if energy else [1,2,3,4],2));cutoff=12 if energy else 5;ref=(4,8,12) if energy else (1,3,5)
 cand={str((*c,cutoff)):data_for_partition(raw,(*c,cutoff),fit,dates) for c in cuts}
 ranked=sorted(cand,key=lambda k:(-cand[k]['sig'],k))
 key=ranked[0];d=cand[key];fixed=cand[str(ref)]
 B,A=d['B'],d['A'];W,w,T,p,P,X=(d[k] for k in ['W','w','T','p','P','X'])
 t0=forecast_total(d,fit);t_fixed=forecast_total(fixed,fit)
 pred={'Prior':np.full(len(p),d['mass'][fit,1].sum()/T[fit].sum()),
       'Ridge':np.clip(ridge().fit(X[fit],p[fit]).predict(X),0.,1.)}
 hg=HistGradientBoostingRegressor(max_depth=3,max_iter=200,learning_rate=.05,l2_regularization=1.,early_stopping=False,random_state=SEED)
 pred['HGB']=np.clip(hg.fit(X[fit],p[fit]).predict(X),0.,1.)
 pred['Simplex LS']=simplex_preds(d,t0);pred['Fixed LS']=simplex_preds(fixed,t_fixed)
 prior=pred['Prior'];step=1 if energy else 7
 pred['Persistence']=np.array([p[i-1] if i>0 and (dates[i]-dates[i-1]).days==step else prior[i] for i in range(len(p))])
 sd=rms(P[fit]-A,axis=0);st=float(rms((T[fit]-t0[fit])/t0[fit]));sh=float(rms(p[fit]-pred['HGB'][fit]))
 rscore=np.abs(T-t0)/t0/st;pscore=np.max(np.abs(P-A)/sd,axis=(1,2));hscore=np.abs(p-pred['HGB'])/sh;score=np.maximum(rscore,pscore);joint=np.maximum(score,hscore)
 # Fixed-profile stability inequality against truth, not a forecast guarantee.
 bounds=np.linalg.norm(W/t0[:,None]-np.einsum('ij,kj->ki',B,d['mass']/T[:,None]),axis=1)/d['sig']
 residuals=np.array([np.linalg.norm(simplex_ls(B,W[i]/t0[i])-d['mass'][i]/T[i]) for i in test])
 assert np.all(residuals<=bounds[test]+1e-7)
 rows=[];oracle_n=0;oracle_err=0.;lp_res=0.;meta={}
 for level in [.90,.95]:
  qp=quant(score[cal],level);qh=quant(joint[cal],level);qs={k:quant(np.abs(p[cal]-v[cal]),level) for k,v in pred.items()}
  meta[str(level)]={'profile_q':qp,'hybrid_q':qh,'direct_q':qs,'profile_total_radius':qp*st,'hybrid_total_radius':qh*st,'hybrid_HGB_halfwidth':qh*sh,'profile_score_covered':int(np.sum(score[test]<=qp)),'hybrid_score_covered':int(np.sum(joint[test]<=qh))}
  check_idx=set(np.linspace(0,len(test)-1,4,dtype=int))
  for kk,i in enumerate(test):
   for method,v in pred.items():
    rows.append((name,group,str(dates[i].date()),level,method,float(p[i]),float(v[i]),max(0,v[i]-qs[method]),min(1,v[i]+qs[method]),True,True,None))
   for method,qq,base in [('Profile LP',qp,'Simplex LS'),('Hybrid LP',qh,'HGB')]:
    l=np.maximum(0,A-qq*sd);u=np.minimum(1,A+qq*sd)
    a=max(w[i],(1-qq*st)*t0[i]);b=(1+qq*st)*t0[i]
    extra=(1,max(0,pred['HGB'][i]-qq*sh),min(1,pred['HGB'][i]+qq*sh)) if method=='Hybrid LP' else None
    v=projected_range(l,u,W[i],a,b,extra=extra)
    if kk in check_idx and level==.90:
     o=original_fractional_oracle(l,u,W[i],a,b,extra=extra)
     assert (o is None)==(v is None), (name,method,i)
     if o is not None:
      err=max(abs(v[0]-o[0]),abs(v[1]-o[1]));oracle_err=max(oracle_err,err);assert err<3e-5,(name,method,i,err)
     oracle_n+=1
    true_joint=(score[i] if method=='Profile LP' else joint[i])<=qq
    if v:
     lp_res=max(lp_res,v[2]);assert not true_joint or v[0]-1e-6<=p[i]<=v[1]+1e-6
    elif true_joint:raise RuntimeError('joint event but infeasible')
    rows.append((name,group,str(dates[i].date()),level,method,float(p[i]),float(pred[base][i]),v[0] if v else np.nan,v[1] if v else np.nan,bool(v),bool(true_joint),float(t0[i])))
 cols=['case','domain','date','level','method','truth','center','lo','hi','feasible','joint_event','total_forecast']
 df=pd.DataFrame(rows,columns=cols)
 # add explicit observation/ground truth data for reproducibility (test rows only)
 dat=pd.DataFrame({'case':name,'date':dates[test].strftime('%Y-%m-%d'),'total':T[test],'observed_total':w[test],'ridge_total':t0[test],'pooled_total':w[test]*(T[fit].sum()/w[fit].sum()),'wind_or_member_share':p[test],'sensitivity_bound':bounds[test],'simplex_vector_error':residuals})
 for j in range(W.shape[1]):dat[f'observed_bin_{j+1}']=W[test,j]
 meta_all={'name':name,'group':group,'n_fit':len(fit),'n_cal':len(cal),'n_test':len(test),'fit_dates':[str(dates[fit[0]].date()),str(dates[fit[-1]].date())],'cal_dates':[str(dates[cal[0]].date()),str(dates[cal[-1]].date())],'test_dates':[str(dates[test[0]].date()),str(dates[test[-1]].date())],'selected':key,'reference':str(ref),'sigma_selected':d['sig'],'sigma_fixed':fixed['sig'],'kappa_selected_full':float(np.linalg.cond(A)),'kappa_fixed_full':float(np.linalg.cond(fixed['A'])),'candidate_sigma':{k:v['sig'] for k,v in cand.items()},'A':A.tolist(),'profile_scales':sd.tolist(),'total_relative_scale':st,'HGB_scale':sh,'levels':meta,'oracle_cases':oracle_n,'oracle_max_difference':oracle_err,'max_lp_witness_residual':lp_res,'stability_checks':len(test),'profile_drift_mean_abs':float(np.mean(np.abs(P[test]-A))),'total_mape_ridge':float(np.mean(abs(T[test]-t0[test])/T[test]))}
 print(name,'n',len(fit),len(cal),len(test),'cut',key,'sigma',d['sig'],fixed['sig'],'oracle',oracle_n,'q',meta['0.9'],flush=True)
 return df,dat,meta_all

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--group',choices=['energy','mobility'],required=True);args=parser.parse_args()
 names=['GB','FR'] if args.group=='energy' else ['DC','Chicago-old','Boston-old','NYC','Philadelphia','Chicago-2025','Boston-2025']
 results=[];details=[];metadata=[]
 for name in names:
  df,dat,meta=eval_case(name,args.group);results.append(df);details.append(dat);metadata.append(meta)
  # resilient checkpoint after each case
  pd.concat(results).to_csv(OUT/f'r06_{args.group}_intervals.csv',index=False)
  pd.concat(details).to_csv(OUT/f'r06_{args.group}_totals.csv',index=False)
  (OUT/f'r06_{args.group}_metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
if __name__=='__main__':main()
