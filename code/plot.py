import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
root=Path(__file__).resolve().parents[1];rr=list(csv.DictReader((root/'results/scenario_summary.csv').open()))
plt.rcParams.update({'font.size':8,'font.family':'DejaVu Sans','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
scale=[0,.05,.1,.25,.5,1]; stress=[0,.025,.05,.1,.2]
fig,ax=plt.subplots(1,2,figsize=(7.0,2.8),layout='constrained')
a=np.array([[next(int(r['identity_fragility']) for r in rr if float(r['scale'])==s and float(r['stress'])==e and float(r['threshold'])==.75) for e in stress]for s in scale])
im=ax[0].imshow(a,cmap='Blues',vmin=0,vmax=41,aspect='auto')
for i in range(len(scale)):
 for j in range(len(stress)):ax[0].text(j,i,a[i,j],ha='center',va='center',color='white' if a[i,j]>25 else '#102e40',fontsize=8)
ax[0].set_xticks(range(5),[f'{x*100:g}%'for x in stress]);ax[0].set_yticks(range(6),[str(x)for x in scale]);ax[0].set_xlabel('RHS stress');ax[0].set_ylabel('Coefficient-envelope scale');ax[0].set_title('(a) Both admissible, distinct solutions')
primary=[r for r in rr if float(r['scale'])==0 and float(r['threshold'])==.75]
issued=np.array([int(r['gate_issued']) for r in primary]);er=np.array([int(r['gate_errors']) for r in primary]);x=np.arange(5)
ax[1].bar(x,issued-er,label='Correct issued',color='#2c8277');ax[1].bar(x,er,bottom=issued-er,label='Wrong issued',color='#c56442');ax[1].bar(x,41-issued,bottom=issued,color='#e0e8ec',label='Deferred')
ax[1].set_xticks(x,[f'{e*100:g}%'for e in stress]);ax[1].set_xlabel('RHS stress (coefficient scale 0)');ax[1].set_ylabel('Held-out weeks');ax[1].set_ylim(0,44);ax[1].legend(loc='upper center',bbox_to_anchor=(.5,-.25),ncol=2,frameon=False,fontsize=7);ax[1].set_title('(b) Decision audit at threshold 75%')
(root/'manuscript').mkdir(exist_ok=True)
fig.savefig(root/'manuscript'/'decision_audit.pdf',bbox_inches='tight')
