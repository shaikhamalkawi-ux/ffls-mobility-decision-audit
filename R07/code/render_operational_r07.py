import pandas as pd,numpy as np,json, pathlib, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=pathlib.Path(__file__).resolve().parents[1];O=ROOT/'results_r07';M=ROOT/'manuscript'
s=pd.read_csv(O/'summary.csv',dtype={'test':str})
primary={'NESO':'2024-25','Elexon':'2025-H2'}
targets=[('NESO','volume'),('NESO','cost'),('Elexon','volume'),('Elexon','accepted'),('Elexon','exposure')]
labels={('NESO','volume'):'NESO NIV proxy',('NESO','cost'):'NESO cost share',('Elexon','volume'):'Elexon NIV',('Elexon','accepted'):'Elexon accepted',('Elexon','exposure'):'Elexon exposure'}
def get(source,target,test,method,d=.25,level=.9,contract='Operations',rule='regret'):
 p=s[(s.source==source)&(s.target==target)&(s.test==test)&(s.method==method)&(s.d==d)&(s.level==level)&(s.contract==contract)&(s.rule==rule)]
 assert len(p)==1,(source,target,test,method,d,len(p));return p.iloc[0]
def ir(r):return f"{int(r.issued)}/{int(r.wrong)}"
def esc(t):return t.replace('&',r'\&').replace('%',r'\%').replace('_',r'\_')
# Main operational table: fixed selected comparator, all primary targets and both horizons.
rows=[]
for source,target in targets:
 for suffix,window in [('', '12h'),('-2h','2h')]:
  t=target+suffix;test=primary[source]
  a=get(source,t,test,'Mass box');b=get(source,t,test,'Mass box',.5);r=get(source,t,test,'Ridge',.5);pref=get(source,t,test,'Prefix',.5)
  rows.append(f"{labels[(source,target)]} & {window} & {int(a.n)} & {int(a.covered)} & {ir(a)} & {ir(b)} & {b.loss:.3f} & {ir(r)} & {r.loss:.3f} & {pref.loss:.3f}"+r"\\")
table=r'''\begin{table*}[t]\centering\caption{New held-out operational targets, Operations contract, nominal 90\%. 12h is the original afternoon experiment; 2h is exploratory. $I/E$ denotes issued/wrong majority direction. Normalized losses at $d=.50$ compare fixed methods; the original primary cost is $d=.25$. Elexon H2 2025; NESO 2024--25. Rows share dates and are not independent.}\label{tab:operational}\footnotesize
\begin{tabular}{llrrrrrrrr}\toprule
& & & \multicolumn{4}{c}{Mass box} & \multicolumn{2}{c}{Ridge} & Prefix\\
Outcome & Window & $n$ & Contained & $I/E_{.25}$ & $I/E_{.50}$ & Loss$_{.50}$ & $I/E_{.50}$ & Loss$_{.50}$ & Loss$_{.50}$\\\midrule
'''+ '\n'.join(rows)+r'''
\bottomrule\end{tabular}\end{table*}
'''
# explicit values for interpretation from selected fixed rows
near=get('Elexon','accepted-2h','2025-H2','Mass box');near50=get('Elexon','accepted-2h','2025-H2','Mass box',.5);pref50=get('Elexon','accepted-2h','2025-H2','Prefix',.5);ridge50=get('Elexon','accepted-2h','2025-H2','Ridge',.5)
ex=get('Elexon','exposure-2h','2025-H2','Ridge',.5);exh=get('Elexon','exposure-2h','2025-H2','HGB',.5)
hy=get('Elexon','accepted-2h','2025-H2','Hybrid 95+95')
p=get('NESO','volume','2024-25','Mass box');c=get('NESO','cost','2024-25','Mass box')
t=get('Elexon','exposure','2025-H2','Mass box')
meta=json.loads((O/'Elexon_metadata.json').read_text())['audit'];m=json.loads((O/'math_checks.json').read_text())
paired=pd.read_csv(O/'paired_loss.csv',dtype={'test':str});pair=paired[(paired.source=='Elexon')&(paired.target=='accepted-2h')&(paired.contract=='Operations')&(paired.test=='2025-H2')&(paired.reference=='Prefix')].iloc[0]
# Figure: 2h accepted and exposure, relative normalized loss across explicit d values.
plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(1,2,figsize=(7.1,2.55),layout='constrained',sharey=True)
styles={'Mass box':('#0b7c6a','o','-'),'Ridge':('#2b62a3','s','-'),'Prefix':('#bb7a1a','^','-'),'Hybrid 95+95':('#7a5899','D','--')}
for a,targ,title in zip(ax,['accepted-2h','exposure-2h'],['Accepted directions','Price-spread exposure']):
 for model,(col,marker,line) in styles.items():
  ys=[get('Elexon',targ,'2025-H2',model,d).loss-d for d in (.1,.25,.5)]
  a.plot([.1,.25,.5],ys,color=col,marker=marker,ms=4,label=model,linestyle=line,linewidth=1.5)
 a.axhline(0,color='#697a80',ls=':',lw=1.2);a.set_xlabel('Assumed deferral cost $d$');a.set_title(title,weight='bold');a.set_xticks([.1,.25,.5]);a.grid(axis='y',alpha=.2)
ax[0].set_ylabel('Mean loss minus always-defer')
ax[0].legend(fontsize=7,loc='lower left',frameon=False)
fig.savefig(M/'operational_loss.pdf',bbox_inches='tight');plt.close(fig)
text=table+r'''
\textbf{Observed outcomes.} Elexon returns 39,406 distinct price/volume slots and 78,636 raw index-provider rows (39,395 price-matched times). Of 39,392 shared NESO/Elexon slots, signed volumes correlate .9154 and signs agree in 94.16\%; no forced equivalence. On the primary long-horizon Operations contract, mass-box supports defer on all 725 NESO volume, 723 NESO cost and all 184 Elexon days per target at $d=.25$. Full containment is not actionable discrimination. The shorter experimental accepted-volume task yields only 2/184 issues, both wrong; both realized shares fall outside the box. The hybrid produces 6 issues/2 wrong and prefix 23/1 (loss .2512 versus always-deferral .25). Thus the mathematical result is conditional; the empirical certificate is not a promise of safety. At $d=.50$ shorter-horizon accepted volume mass box issues 25/184 with 4 wrong and loss .4777; prefix issues 74/184 with 15 wrong and lower .4514, ridge 58/12 and .4614. Directional risk and loss differ. For 2h price exposure, ridge gives mean loss .4933 (22/10) versus box .5000, but its exposure-weighted loss is .5104, worse than always-defer .5000; HGB's weighted loss .4803 is better under this specified proxy only. Figure~\ref{fig:oploss} shows the sensitivity, not actual savings. The main result is an evidence boundary: even operational prefixes and observed costs do not produce uniformly informative certificates; alternative direct methods can be more useful at high deferral penalties. 
\begin{figure*}[t]\centering\includegraphics[width=.83\textwidth]{operational_loss.pdf}\caption{Elexon 2-hour exploratory H2 2025 results, nominal 90\%, same Operations contract. Negative values improve on always deferring for the declared normalized loss; this is not a measured fiscal saving. The exposure-weighted version is distinct and recorded in the full summary.}\label{fig:oploss}\end{figure*}
'''
(M/'operational_results.tex').write_text(text)
(M/'operational_abstract.tex').write_text(r'''New paired balancing records (117,565 NESO half-hours and 39,406 Elexon settlement half-hours) test actual directional volumes, accepted actions and a price-spread exposure proxy. Long-horizon regret certificates defer at cost .25; a shorter accepted-volume task issues 25/184 at cost .50 with four wrong and normalized loss .478 versus .451 for prefix persistence. Positive findings and unfavorable comparators are retained.''')
(M/'r07_verification.tex').write_text(f"R07 adds {m['lp_box_synthetic']:,} synthetic and {m['lp_box_real']:,} real independent box-LP checks (maximum discrepancy $8.9\\times10^{{-16}}$), {m['closed_form_regret']:,} closed-form regret and {m['worst_loss']:,} worst-loss checks. All {m['joint_containment']:,} realized joint-score containment checks and {m['realized_regret_bound']:,} contained-state regret-bound assertions pass; these are computational assertions, not independent operations.")
# SI source and splits.
audit=r'''\begin{center}\begin{tabular}{lr}\toprule
Elexon intake field & Count\\\midrule
Daily settlement-price slots & 39,406\\
Raw MID records & 78,636\\
Price slots with eligible MID & 39,395\\
Conflicting provider timestamps & 0\\
Invalid offer/bid sign slots & 0\\
NESO--Elexon matched times & 39,392\\
Sign agreement & 94.156\%\\
Pearson correlation & 0.915442\\\bottomrule\end{tabular}\end{center}
The January 2024 pilot contains 1,488 matched times and 97.917\% sign agreement; the expanded archive is less concordant. No forced sign alignment, no claim of identical datasets. Source snapshot verifies 848 price/index responses and 57 initial-file digests; all 39 R06 result files and 18 input files retained byte-identically. 
'''
meta=[]
for name in ('NESO','NESO_near','Elexon','Elexon_near'):
 meta.extend(json.loads((O/(name+'_metadata.json')).read_text())['fits'])
audit+=r'''\begin{center}\begin{tabular}{llrrrr}\toprule Source & Target & Fit & Cal. & Test & 2026\\\midrule
'''
for r in meta:
 if r['contract']!='Operations':continue
 tests=list(r['tests'].values())
 audit+=f"{r['source']} & {r['target']} & {r['fit']} & {r['cal']} & {tests[0]} & {tests[1]}"+r"\\"+'\n'
audit+=r'\bottomrule\end{tabular}\end{center}'+'\nEach fit uses its own historic outcome. Test columns: NESO 2024--25, Elexon 2025 H2. Elexon 2026 Q1 is descriptive ($n=89$). Exclusions are recorded by date, target and reason. No missing future variable is imputed.\n'
(M/'operational_audit.tex').write_text(audit)
# SI table of detailed primary+temporal results across all tasks: d=.25 and .50, fixed methods.
parts=[]
for d in (.25,.5):
 st=r'''\begingroup\scriptsize\begin{longtable}{llrrrrrrr}\toprule
Source/target & Test & $n$ & Box cov. & Box $I/E$ & Box loss & Ridge $I/E$ & Ridge loss & Prefix loss\\\midrule
\endfirsthead\toprule
Source/target & Test & $n$ & Box cov. & Box $I/E$ & Box loss & Ridge $I/E$ & Ridge loss & Prefix loss\\\midrule\endhead
'''
 for source,targ in targets:
  for suf in ('','-2h'):
   target=targ+suf
   for test in [primary[source],'2026' if source=='NESO' else '2026-Q1']:
    a=get(source,target,test,'Mass box',d);b=get(source,target,test,'Ridge',d);c=get(source,target,test,'Prefix',d)
    st+=f"{source} {target} & {test} & {int(a.n)} & {int(a.covered)} & {ir(a)} & {a.loss:.4f} & {ir(b)} & {b.loss:.4f} & {c.loss:.4f}"+chr(92)*2+'\n'
 # fix line-ending: raw string r'\' is two backslashes
 st+=r'''\bottomrule\end{longtable}\endgroup'''+'\n'
 parts.append(f"\\paragraph{{Nominal 90\\%, Operations contract, minimax regret, $d={d:.2f}$.}}\n"+st)
si='\n'.join(parts)
# Hybrid full comparative exposure-weighted outcomes (select both windows/test)
si+=r'''\paragraph{Elexon exposure-weighted sensitivity.} The following ratios weight measured price-spread exposure mass, not actual net cost. The same held-out dates are repeated across methods. \begin{center}\begin{tabular}{llrrrr}\toprule
Outcome & Test & $n$ & Box & Ridge & HGB\\\midrule
'''
for targ in ['exposure','exposure-2h']:
 for test in ['2025-H2','2026-Q1']:
  a=get('Elexon',targ,test,'Mass box',.5);b=get('Elexon',targ,test,'Ridge',.5);c=get('Elexon',targ,test,'HGB',.5)
  si+=f"{targ} & {test} & {int(a.n)} & {a.exposure_weighted_loss:.4f} & {b.exposure_weighted_loss:.4f} & {c.exposure_weighted_loss:.4f}"+r"\\"+'\n'
si+=r'''\bottomrule\end{tabular}\end{center}
At $d=.25$, the two accepted-direction mass-box issues in H2 2025 shorter horizon both fall outside the calibrated interval (2025-08-14, actual share .597703, support [0,.481723], negative direction; 2025-11-15, actual .353561, support [.512683,1], positive direction). Both fail the joint score. Correctness conditional on support therefore does not imply population-level risk. The exploratory intersection is only nominal 90\%, with six issues/two wrong and loss .2542 on these 184 dates. It does not beat the prefix baseline (.2512). Paired mass-box minus prefix loss at $d=.25$ is .0028, the descriptive circular block interval [--.0082,.0169]. All 260 paired contrasts and 6,720 summary settings are in CSV; no selection-adjusted inference.
'''
si+=f"\nIndependent QA: {m['closed_form_regret']:,} direct regret and {m['worst_loss']:,} worst-loss evaluations, {m['decision']:,} decision comparisons; {m['lp_box_synthetic']:,} synthetic and {m['lp_box_real']:,} real LP endpoint checks, maximum discrepancy $8.9\\times10^{{-16}}$. {m['joint_containment']:,} joint-event share checks and {m['realized_regret_bound']:,} realized regret bounds on contained states pass. App math: 6,864 calculator comparisons, 2 invalid-input checks; 6,720 unique aggregate settings. All 20 target/source/horizon/test cases.\n"
(M/'operational_si_results.tex').write_text(si)
print('summary rows',len(s),'repeated policy rows',int(s.n.sum()),'unique case/target test rows',int(s[(s.contract=='Operations')&(s.level==.9)&(s.method=='Mass box')&(s.d==.25)&(s.rule=='regret')].n.sum()))
