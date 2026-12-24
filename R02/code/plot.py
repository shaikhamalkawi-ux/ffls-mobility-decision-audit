import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1];d=pd.read_csv(root/'results/decision_audit.csv')
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,ax=plt.subplots(1,2,figsize=(7.1,2.65),layout='constrained')
cases=['DC-workday','Chicago-weekday']; labels=['DC','Chicago'];tss=[.65,.75,.85]
for i,(name,label) in enumerate(zip(cases,labels)):
 a=ax[i];g=d[(d.source==name)&(d.rhs_stress>0)&(d.coefficient_scale>0)]
 for k,col,m in [('gate','#476c91','Rectangular'),('massgate','#1a8c79','Mass-conditioned')]:
  ry=[];re=[]
  for t in tss:
   z=g[g.threshold==t];issued=z[k].isin(['above','below']);err=(issued&(z[k]!=z.actual)).sum()
   ry.append(issued.sum()-err);re.append(err)
  x=np.arange(3)+(-.18 if k=='gate' else .18)
  a.bar(x,ry,width=.32,color=col,label=m+' correct')
  a.bar(x,re,width=.32,bottom=ry,color='#d55e56',label='Observed error' if k=='gate' else None,hatch='//' if k=='massgate' else None)
  for j,(good,bad) in enumerate(zip(ry,re)):
   if good+bad:a.text(x[j],good+bad+.45,str(good+bad),ha='center',fontsize=8)
 a.set_xticks(np.arange(3),['65%','75%','85%']);a.set_xlabel('Member-share threshold');a.set_title(label+' · '+str(len(g)//3)+' scenarios/threshold',fontsize=10);a.set_ylim(0,28);a.grid(axis='y',alpha=.19);a.set_axisbelow(True)
ax[0].set_ylabel('Issued decisions (scenario count)')
h,l=ax[0].get_legend_handles_labels();fig.legend(h,l,loc='outside lower center',ncol=3,frameon=False,fontsize=8)
fig.savefig(root/'manuscript'/'decision_audit.pdf')
