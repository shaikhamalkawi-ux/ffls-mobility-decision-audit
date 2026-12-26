from operational_r07 import *
KEY=['source','target','contract','test','level','method','d','rule']
summaries=[];paired=[]
for f in sorted(OUT.glob('*_decisions.csv.gz')):
 if '_prefix_' in f.name or '_hybrid_' in f.name:continue
 df=pd.read_csv(f,dtype={'test':str},low_memory=False)
 prefix=f.with_name(f.name.replace('_decisions','_prefix_decisions'))
 if prefix.exists():df=pd.concat([df,pd.read_csv(prefix,dtype={'test':str},low_memory=False)],ignore_index=True)
 hybrid=f.with_name(f.name.replace('_decisions','_hybrid_decisions'))
 if hybrid.exists():df=pd.concat([df,pd.read_csv(hybrid,dtype={'test':str},low_memory=False)],ignore_index=True)
 if df.empty:continue
 df['weighted_loss']=df.loss*df.total
 df['weighted_regret']=df.regret*df.total
 df['width']=df.hi-df.lo
 df['err']=abs(df.p-df.point)
 agg=df.groupby(KEY,dropna=False).agg(n=('date','size'),issued=('issued','sum'),wrong=('wrong','sum'),covered=('covered','sum'),mean_width=('width','mean'),mae=('err','mean'),loss=('loss','mean'),regret=('regret','mean'),wtloss=('weighted_loss','sum'),wtregret=('weighted_regret','sum'),sumweight=('total','sum')).reset_index()
 agg['wrong_given_issue']=agg.wrong/agg.issued.replace(0,np.nan)
 # ONLY Elexon exposure treated as within same compatible currency definition.
 mask=(agg.source=='Elexon')&(agg.target.str.startswith('exposure'))
 agg['exposure_weighted_loss']=np.where(mask,agg.wtloss/agg.sumweight,np.nan)
 agg['exposure_weighted_regret']=np.where(mask,agg.wtregret/agg.sumweight,np.nan)
 agg=agg.drop(columns=['wtloss','wtregret','sumweight']);summaries.append(agg)
 # Paired daily contrasts, frozen primary d=.25 level .90, each same-information contract.
 g=df[(df.level==.9)&(df.d==.25)&(df.rule=='regret')]
 for key,z in g.groupby(['source','target','contract','test']):
  p=z.pivot(index='date',columns='method',values='loss').sort_index()
  n=len(p); rng=np.random.default_rng(SEED); b=28; m=int(np.ceil(n/b))
  idx=(rng.integers(0,n,(2000,m))[:,:,None]+np.arange(b)[None,None,:])%n
  idx=idx.reshape(2000,-1)[:,:n]
  for method in ['Ridge','HGB','CQR','Mass point','Prior','Prefix','Hybrid 95+95']:
   if method not in p:continue
   v=(p['Mass box']-p[method]).to_numpy()
   assert np.isfinite(v).all()
   draws=v[idx].mean(1)
   paired.append(dict(zip(['source','target','contract','test'],key),reference=method,n=n,delta=float(v.mean()),lo=float(np.quantile(draws,.025)),hi=float(np.quantile(draws,.975))))
s=pd.concat(summaries,ignore_index=True)
s.to_csv(OUT/'summary.csv',index=False);pd.DataFrame(paired).to_csv(OUT/'paired_loss.csv',index=False)
print('summary rows',len(s),'paired rows',len(paired))
p=s[(s.level==.9)&(s.d==.25)&(s.rule=='regret')&(s.contract=='Operations')&s.method.isin(['Mass box','Ridge','HGB','CQR'])][['source','target','test','method','n','issued','wrong','covered','loss','regret','exposure_weighted_loss']]
print(p.to_string(index=False,float_format=lambda x:'%.4f'%x))
