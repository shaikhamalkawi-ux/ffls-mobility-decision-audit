from pathlib import Path
import pandas as pd, numpy as np, matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[1];O=R/'results';M=R/'manuscript'
s=pd.read_csv(O/'r06_summary.csv');l=pd.read_csv(O/'r06_labelled_summary.csv')
p=s[(s.level==.9)&(s.threshold==.4)&(s.domain=='energy')];q=l[(l.level==.9)&(l.threshold==.4)&(l.domain=='energy')]
names=['GB','FR','GB-2026']
def at(a,case,m,contract=None):
 b=a[(a.case==case)&(a.method==m)]
 if contract:b=b[b.contract==contract]
 assert len(b)==1,(case,m,contract,b)
 return b.iloc[0]
def tab(path,body): (M/path).write_text(body)
body=r'''\begin{table}[t]\centering
\caption{Energy issue/wrong counts, $t=.40$, nominal 90\%. The information arm is exploratory; 2026 is a separate temporal check.}
\label{tab:frontier}\scriptsize
\begin{tabular}{lrrr}\toprule
Method/contract & GB (731)& FR (726)& GB26 (358)\\\midrule
'''
for meth,contract,label in [('Profile LP',None,'Aggregate profile LP'),('Hybrid LP',None,'Aggregate hybrid'),('HGB',None,'Aggregate HGB'),('Mass box','Target-labelled','Wind-only mass box'),('Mass box','All-labelled','All-label mass box'),('Joint mass+HGB','All-labelled','All-label joint box'),('Ridge','All-labelled','All-label ridge'),('CQR','All-labelled','All-label CQR')]:
 vals=[at(p if contract is None else q,c,meth,contract) for c in names]
 body+=label+' & '+' & '.join(f'{int(v.issued)}/{int(v.wrong)}' for v in vals)+r'\\'+'\n'
body+=r'\bottomrule\end{tabular}\end{table}'
tab('frontier.tex',body)
body=r'''\begin{table*}[t]\centering
\caption{All-label energy arm at 90\%, $t=.40$. MAE and mean width in percentage points; coverage is empirical, count out of test $n$; cost uses unit wrong and 0.25 per defer.}
\label{tab:cost}\footnotesize
\begin{tabular}{llrrrrrr}\toprule
Case & Method & MAE & Width & Contained/$n$ & Issued & Wrong & Cost\\\midrule
'''
for c in names:
 for meth in ['Ridge','CQR','Mass box','Joint mass+HGB']:
  v=at(q,c,meth,'All-labelled');body+=f'{c} & {meth} & {v.mae_pp:.2f} & {100*v.avg_width:.2f} & {int(v.covered)}/{int(v.n)} & {int(v.issued)} & {int(v.wrong)} & {v["cost_0.25"]:.3f}'+r'\\'+'\n'
body+=r'\bottomrule\end{tabular}\end{table*}'
tab('cost.tex',body)
# sensitivity (full all contracts summaries supplied machine-readable; curated tables)
body=r'''\begin{table}[h]\centering\caption{All seven mobility cohorts, all-label mass box, 90\%, $t=.75$. Earlier R05 two-class audit is preserved, not paired under identical information.}
\begin{tabular}{lrrrrr}\toprule
Cohort & $n$ & Above & Contained & Issued & Wrong\\\midrule
'''
m=l[(l.domain=='mobility')&(l.level==.9)&(l.threshold==.75)&(l.contract=='All-labelled')&(l.method=='Mass box')]
for _,v in m.iterrows():body+=f'{v.case} & {int(v.n)} & {int(v.above_truth)} & {int(v.covered)} & {int(v.issued)} & {int(v.wrong)}'+r'\\'+'\n'
body+=r'\bottomrule\end{tabular}\end{table}'
tab('mobility.tex',body)
# Chart: rate and width frontier, distinct proxy contracts. Annotation actual N issue/errors
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans','pdf.fonttype':42})
fig,axs=plt.subplots(1,2,figsize=(7.1,2.5),layout='constrained')
x=np.arange(3);cmap=['#718096','#2b6cb0','#147d72']
contracts=[None,'Target-labelled','All-labelled'];labels=['Aggregate','Wind labelled','All labelled']
for j,(contract,label) in enumerate(zip(contracts,labels)):
 rows=[at(p if contract is None else q,c,'Profile LP' if contract is None else 'Mass box',contract) for c in names]
 yi=[100*v.issued/v.n for v in rows];wi=[100*v.avg_width for v in rows]
 for ax,y in [(axs[0],yi),(axs[1],wi)]:ax.bar(x+(j-1)*.24,y,.22,label=label,color=cmap[j])
 for k,v in enumerate(rows):axs[0].text(k+(j-1)*.24,yi[k]+1.3,f'{int(v.issued)}/{int(v.wrong)}',ha='center',fontsize=6.6,rotation=0)
for ax in axs:ax.set_xticks(x,['GB 24–25','FR 24–25','GB 2026']);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
axs[0].set_ylabel('Issued (% of test)');axs[0].set_ylim(0,73);axs[0].set_title('Decision issuance · counts issued/wrong')
axs[1].set_ylabel('Average interval width (pp)');axs[1].set_ylim(0,110);axs[1].set_title('Informative width')
axs[1].legend(frameon=False,loc='upper right',fontsize=7)
fig.savefig(M/'frontier.pdf',bbox_inches='tight');plt.close(fig)
# costs vs deferral cost exact linear curves and crossing (not actual monetary cost)
fig,axs=plt.subplots(1,3,figsize=(7.2,2.3),layout='constrained')
cc=np.linspace(0,.12,100)
for ax,c in zip(axs,names):
 for meth,color,ls in [('Mass box','#147d72','-'),('Ridge','#a84332','--'),('CQR','#4866a7',':')]:
  v=at(q,c,meth,'All-labelled');cost=(v.wrong+cc*(v.n-v.issued))/v.n;ax.plot(cc,cost,label=meth,color=color,ls=ls,lw=1.8)
 ax.set_title(c);ax.set_xlabel('Defer cost');ax.grid(alpha=.2)
axs[0].set_ylabel('Mean decision cost');axs[-1].legend(frameon=False,fontsize=7)
fig.savefig(M/'cost_curve.pdf',bbox_inches='tight');plt.close(fig)
