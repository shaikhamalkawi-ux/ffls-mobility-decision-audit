from pathlib import Path
from fractions import Fraction as F
import pandas as pd,json
root=Path(__file__).resolve().parents[1];m=root/'manuscript'
d=json.loads((root/'data/divvy_manifest.json').read_text())
def wr(n,s):(m/n).write_text(s)
s=[r'\begin{longtable}{lrrr}',r'\toprule Archive & Trips & Customer & Subscriber\\\midrule',r'\endhead']
for a in d['archives']:
 s.append(a['archive'].replace('_',r'\_')+f" & {a['rows']:,} & {a['customer']:,} & {a['subscriber']:,}"+r'\\')
 s.append(r'\multicolumn{4}{l}{\footnotesize\texttt{'+a['sha256']+r'}}\\')
s+= [r'\bottomrule\end{longtable}',r'Derived study daily aggregate SHA-256: \url{'+d['daily_sha256']+r'}.']
wr('archives_table.tex','\n'.join(s))
meta=json.loads((root/'results/metadata.json').read_text());s=[]
for a in meta:
 s.extend([r'\subsection*{'+a['source']+'}',f"Training: {a['train']} weeks ({a['train_dates'][0]} to {a['train_dates'][1]}). Test: {a['test']} weeks ({a['test_dates'][0]} to {a['test_dates'][1]}). Determinant: $"+a['det']+'$.'])
 for k,label in [('A','A'),('M0','M^0'),('N0','N^0')]:
  s.append(r'\['+label+r'=\begin{pmatrix}'+r'\\'.join(' & '.join(r'\frac{'+v.split('/')[0]+'}{'+v.split('/')[1]+'}'for v in row) for row in a[k])+r'\end{pmatrix}.\]')
 s.append(f"Pooled prior share: {float(F(a['prior_share']))*100:.2f}\\%. Share MAE (pp): pooled {100*a['prior_share_MAE']:.2f}, monthly {100*a['season_share_MAE']:.2f}, unclipped center {100*a['center_share_MAE']:.2f}. Negative center count: {a['negative_centers']}.")
wr('matrices.tex','\n'.join(s))
c=[json.loads(l) for l in (root/'results/exact_certificates.jsonl').open()]
wk=pd.read_csv(root/'results/weekly_observations.csv')
s=[]
for name,week,scale,stress in [('Chicago-weekday','2019-03-11','1/20','1/5'),('DC-workday','2012-03-12','1/20','1/10')]:
 z=next(z for z in c if z['source']==name and z['week']==week and z['scale']==scale and z['stress']==stress)
 w=wk[(wk.source==name)&(wk.week==week)].iloc[0];s.append(r'\subsection*{'+name+'; '+week+'}')
 s.append(f"Observed inputs $b=({w.b_work},{w.b_other})^T$, $T={z['T']}$, observed member share {100*float(F(z['truth'])):.4f}\\%; $s={scale}$, $\\epsilon={stress}$. The exact stress window is {float(F(z['window'][0])):.6f}--{float(F(z['window'][1])):.6f}. Both candidates are admissible and distinct. The following values are rounded for display.")
 s.append(r'\begin{center}\begin{tabular}{lrrr}\toprule Convention/class&Lower&Center&Upper\\\midrule')
 for k in ['M','TA']:
  for j in [0,1]:
   s.append(f"{k}/"+('Nonmember' if j==0 else 'Member')+' & '+' & '.join(f"{float(F(z[k][b][j])):,.2f}"for b in ['L','x','U'])+r'\\')
 s.append(r'\bottomrule\end{tabular}\end{center}')
 s.append(r'\begin{center}\begin{tabular}{lrr}\toprule Range&Lower (\%)&Upper (\%)\\\midrule')
 for k,label in [('box1','M box'),('box4','TA box'),('mass1','M mass'),('mass4','TA mass')]:
  s.append(label+' & '+' & '.join(f'{100*float(F(v)):.4f}'for v in z[k])+r'\\')
 s.append(r'\bottomrule\end{tabular}\end{center}')
 s.append('At 75\\%, the rectangular gate defers while the mass-conditioned gate issues '+('above, correctly relative to the observation.' if name.startswith('Chicago') else 'below, incorrectly relative to the observation.'))
wr('examples.tex','\n'.join(s))
r=pd.read_csv(root/'results/decision_audit.csv');s=[]
for name,g in r.groupby('source',sort=False):
 s.append(r'\subsection*{'+name+'}')
 s.append(r'\begin{center}\begin{tabular}{llrrrrrr}\toprule Scope&$t$&$n$&Joint&Rect.&Mass&TA box in&TA mass in\\\midrule')
 for lab,z in [('Positive RHS',g[g.rhs_stress>0]),('Genuine FFLS',g[(g.rhs_stress>0)&(g.coefficient_scale>0)])]:
  for t in [.65,.75,.85]:
   y=z[z.threshold==t]
   def ie(k):
    i=y[k].isin(['above','below']);return f'{i.sum()}/{(i&(y[k]!=y.actual)).sum()}'
   s.append(f'{lab}&{t:.2f}&{len(y)}&{y.joint_admissible.sum()}&{ie("gate")}&{ie("massgate")}&{y.box_truth.sum()}&{y.mass_truth.sum()}'+r'\\')
 s.append(r'\bottomrule\end{tabular}\end{center}')
wr('summary_tables.tex','\n'.join(s))
