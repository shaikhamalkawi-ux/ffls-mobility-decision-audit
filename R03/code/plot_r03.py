from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
root=Path(__file__).resolve().parents[1]
df=pd.read_csv(root/'results/scenario_summary.csv').query('scale>0 and stress>0 and threshold==0.75')
df['group']=df.pair.map(lambda p:'Monthly' if 'monthly' in p else 'Legacy' if 'workday' in p else 'Local pooled' if p.split('_')[0]==p.split('_')[2] else 'Transfer')
z=df.groupby(['group','total_band'])[['n','bandgate_issued','bandgate_errors']].sum()
fig,axs=plt.subplots(1,3,figsize=(7.2,2.65),sharey=True)
for ax,g in zip(axs,['Local pooled','Transfer','Monthly']):
    o=z.loc[g]; x=np.arange(5); er=o.bandgate_errors/o.n*100; cr=(o.bandgate_issued-o.bandgate_errors)/o.n*100
    ax.bar(x,cr,color='#217b79',label='Correct');ax.bar(x,er,bottom=cr,color='#d47751',label='Error')
    ax.set_title(g,fontsize=10);ax.set_xticks(x,['0','2.5','5','10','20'],fontsize=8);ax.set_xlabel('Total half-width (%)',fontsize=8);ax.grid(axis='y',alpha=.25);ax.set_axisbelow(True)
axs[0].set_ylabel('Issued / all systems (%)',fontsize=9)
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False,fontsize=9)
fig.subplots_adjust(top=.75,left=.08,right=.99,bottom=.23,wspace=.18)
fig.savefig(root/'manuscript/interval_tradeoff.pdf',bbox_inches='tight')
