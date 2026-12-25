"""Generate R05 manuscript tables and figures exclusively from executed evidence."""
import csv,json,pathlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from fractions import Fraction as F
P=pathlib.Path(__file__).resolve().parents[1];R=P/'results';M=P/'manuscript'
m=json.loads((R/'r05_metadata.json').read_text());dm=json.loads((R/'r05_diurnal_metadata.json').read_text());meta={x['origin']:x for x in m+[dm]}
diags=json.loads((R/'r05_scale_diagnostic.json').read_text())+[json.loads((R/'r05_diurnal_scale_diagnostic.json').read_text())];diag={x['source']:x for x in diags}
s=pd.concat([pd.read_csv(R/'r05_summary.csv'),pd.read_csv(R/'r05_diurnal_summary.csv')])
d=pd.concat([pd.read_csv(R/'r05_decomposition_annual.csv'),pd.read_csv(R/'r05_diurnal_decomposition_annual.csv')])
a=pd.read_csv(R/'r05_diurnal_annual_primary.csv')
names={'GB-grid':'GB weekly','GB-06UTC':'GB 06 UTC','Chicago-2025':'Chicago 2025','Boston-2025':'Boston 2025'}
keys=['GB-grid','GB-06UTC','Chicago-2025','Boston-2025']
def row(n,method,threshold='3/4',nom='9/10'):
 z=s[(s.origin==n)&(s.method==method)&(s.threshold==threshold)&(s.nominal==nom)];assert len(z)==1;(q,)=z.to_dict('records');return q
def primary(n):return row(n,'FFLS calibrated total s0.10 e0.10')
def ridge(n):return row(n,'Direct ridge')
def tbl(p,lines): (M/p).write_text('\n'.join(lines)+'\n')
# Main primary table: explicit deferral, MAE, comparative issues. Percentage-point MAE not constrained to [0,100] for FFLS.
b=[r'\begin{table*}[t]',r'\caption{New held-out cases. Primary configuration $.10/.10$, threshold $.75$, nominal $90\%$. Pooled and direct MAE in percentage points (pp); condition and cap are fit-only. Issue columns are issued/wrong. All primary FFLS widths are 1 with no admitted cases, hence no informative coverage.}',r'\label{tab:r05main}',r'\centering\footnotesize\setlength{\tabcolsep}{5.4pt}',r'\begin{tabular}{lrrrrrrrrr}\toprule',r'Case & Fit/cal/test & $\kappa_2(A)$ & $s_*$ & Pooled MAE & Direct MAE & Total band in & FFLS issue & Direct issue & Direct share in\\\midrule']
for n in keys:
 x=meta[n];q=primary(n);z=ridge(n);g=diag[n]
 b.append(f"{names[n]} & {x['fit']}/{x['cal']}/{x['test']} & {g['condition_2']:.2f} & {g['scale_cap_float']:.6f} & {100*x['mae']['Forecast FFLS center (unclipped)']:.2f} & {100*x['mae']['Direct ridge']:.2f} & {x['total_coverage90']}/{x['test']} & {q['issued']}/{q['errors']} & {z['issued']}/{z['errors']} & {z['covered']}/{z['n']}"+r'\\')
b += [r'\bottomrule\end{tabular}',r'\end{table*}'];tbl('r05_primary.tex',b)
b=[r'\begin{table}[t]',r'\caption{Unclipped inverse error decomposition in pp on new test cases. Components are mean absolute, not additive. Pooled cancellation is algebraic.}',r'\label{tab:r05decomp}',r'\centering\scriptsize\begin{tabular}{llrrr}\toprule',r'Case & Forecast & Mass & Profile & Net MAE\\\midrule']
for n in keys:
 for k in ('Pooled','Ridge-total'):
  q=d[(d.source==n)&(d.method==k)]
  vals=[np.average(q[c],weights=q.n) for c in ['mass_component_mae_pp','profile_component_mae_pp','mae_pp']]
  b.append(f"{names[n]} & {k} & {vals[0]:.2f} & {vals[1]:.2f} & {vals[2]:.2f}"+r'\\')
b+=[r'\bottomrule\end{tabular}\end{table}'];tbl('r05_decomp.tex',b)
# SI per-method, primary
b=[r'\begin{table}[H]',r'\caption{R05 primary case summary. Coverage is share containment; for inadmission, [0,1] is diagnostic only. Prior-day label in the daily case is shown as Previous period.}',r'\centering\small\begin{tabular}{llrrrrrr}\toprule',r'Case & Method & $n$ & Admit & Cover & Issue & Wrong & Width\\\midrule']
methods=[('FFLS calibrated total s0.10 e0.10','FFLS pooled'),('FFLS ridge total','FFLS ridge total'),('Weekday profile','Early profile'),('Direct ridge','Direct ridge'),('Month prior','Month prior'),('Previous week','Previous period')]
for n in keys:
 for method,label in methods:
  z=row(n,method);b.append(f"{names[n]} & {label} & {z['n']} & {z['admitted']} & {z['covered']} & {z['issued']} & {z['errors']} & {z['width']:.3f}"+r'\\')
 b.append(r'\addlinespace')
b += [r'\bottomrule\end{tabular}\end{table}'];tbl('r05_supp_primary.tex',b)
b=[r'\begin{table}[H]',r'\caption{Daily exploratory GB experiment held-out chronology, primary decision threshold and nominal level. No 2026 sample was used in fitting or calibration.}',r'\centering\small\begin{tabular}{llrrrrrr}\toprule',r'Year & Method & $n$ & Admit & Cover & Issue & Wrong & MAE (pp)\\\midrule']
for y in (2024,2025,2026):
 for k,label in methods:
  z=a[(a.year==y)&(a.method==k)].iloc[0]
  mae='--' if pd.isna(z.mae_pp) else f'{z.mae_pp:.2f}'
  b.append(f"{y} & {label} & {z.n} & {z.admitted} & {z.share_covered} & {z.issued} & {z.errors} & {mae}"+r'\\')
 b.append(r'\addlinespace')
b+=[r'\bottomrule\end{tabular}\end{table}'];tbl('r05_supp_daily.tex',b)
b=[r'\begin{table}[H]',r'\caption{All nonzero issued calibrated-total FFLS sensitivity configurations at nominal 90\%. These are descriptive repeated configurations, not additional independent samples.}',r'\centering\small\begin{tabular}{lrrrrrrr}\toprule',r'Case & $s$ & $\epsilon$ & $t$ & Admit & Issue & Wrong & Cover\\\midrule']
for _,q in s[(s.method.str.startswith('FFLS calibrated total'))&(s.nominal=='9/10')&(s.issued>0)].iterrows():
 st,ep=q.method.split()[-2:];b.append(f"{names[q.origin]} & {st[1:]} & {ep[1:]} & {float(F(q.threshold)):.2f} & {q.admitted} & {q.issued} & {q.errors} & {q.covered}"+r'\\')
b+=[r'\bottomrule\end{tabular}\end{table}'];tbl('r05_supp_sensitivity.tex',b)
# High-clarity single column figure: two partitions and exact fit separation.
plt.rcParams.update({'font.size':8,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans','pdf.fonttype':42,'ps.fonttype':42})
fig,axs=plt.subplots(1,2,figsize=(6.85,2.65),gridspec_kw={'width_ratios':[1,1.12]},layout='constrained')
labels=['GB weekly','GB 06 UTC','Chicago 2025','Boston 2025'];y=np.arange(4);color=['#b45d3d','#267c81','#6585a0','#6585a0']
k=[diag[n]['condition_2'] for n in keys]
axs[0].barh(y,k,color=color,height=.58);axs[0].set_xscale('log');axs[0].set_xlim(1,2700);axs[0].invert_yaxis();axs[0].set_yticks(y,labels);axs[0].set_xlabel(r'Condition number $\kappa_2(A)$ (log scale)');axs[0].grid(axis='x',alpha=.25)
for i,v in enumerate(k):axs[0].text(v*1.10,i,f'{v:.2f}',va='center',fontsize=8)
q=d[d.method=='Pooled']
xm=[np.average(q[q.source==n].mass_component_mae_pp,weights=q[q.source==n].n) for n in keys]
xp=[np.average(q[q.source==n].profile_component_mae_pp,weights=q[q.source==n].n) for n in keys]
xn=[np.average(q[q.source==n].mae_pp,weights=q[q.source==n].n) for n in keys]
axs[1].scatter(xm,y-.15,label='Mass component',marker='o',color='#b45d3d');axs[1].scatter(xp,y+.15,label='Profile component',marker='s',color='#267c81');axs[1].scatter(xn,y,label='Net error',marker='D',color='#26364a')
axs[1].set_xscale('log');axs[1].set_xlim(3,12000);axs[1].set_yticks(y,[]);axs[1].invert_yaxis();axs[1].set_xlabel('Mean absolute error component (pp, log)');axs[1].grid(axis='x',alpha=.25);axs[1].legend(loc='lower right',fontsize=7,frameon=False)
fig.savefig(M/'r05_conditioning.pdf');plt.close(fig)
