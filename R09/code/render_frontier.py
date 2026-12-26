"""Render one publication plot and app data from new aggregate results."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
a=argparse.ArgumentParser();a.add_argument('--results',required=True);a.add_argument('--out',required=True);a=a.parse_args()
r=Path(a.results);o=Path(a.out);o.mkdir(parents=True,exist_ok=True)
stage=pd.concat([pd.read_csv(r/'stage_summary.csv'),pd.read_csv(r/'nested_stage_summary.csv')],ignore_index=True)
pol=pd.concat([pd.read_csv(r/'policy_summary.csv'),pd.read_csv(r/'nested_policy_summary.csv')],ignore_index=True)
def clean(x):return json.loads(x.to_json(orient='records'))
base=['case','level','mode','method','budget','n','issued','wrong','covered','width','empty']
(o/'frontier_data.json').write_text(json.dumps({'stage':clean(stage[base]),'policy':clean(pol[base+['queries']]),'oracle':clean(pd.read_csv(r/'oracle_summary.csv')[['case','level','mode','min_queries','n']]),'samples':json.loads((r/'samples.json').read_text())},separators=(',',':')))
e=['GB','FR','GB-2026'];style={'Mass frontier':('#667780','o','--'),'Nested joint':('#087764','o','-'),'Ridge':('#204b87','s','--'),'CQR':('#a84b2f','^',':')}
fig,ax=plt.subplots(1,2,figsize=(7.2,2.65));fig.subplots_adjust(left=.105,right=.98,top=.85,bottom=.29,wspace=.34)
coord=[]
for method,(c,mark,ls) in style.items():
 d=stage[(stage.case.isin(e))&(stage.level==.9)&(stage['mode']=='static')&(stage.method==method)]
 p=pol[(pol.case.isin(e))&(pol.level==.9)&(pol['mode']=='static')&(pol.method==method)]
 xx=[];yy=[];ww=[]
 for k,g in d.groupby('budget'):
  pg=p[p.budget==k];x=int(k);width=float((g.width*(g.n-g.empty)).sum()/(g.n-g.empty).sum());issued=float(pg.issued.sum()/pg.n.sum())
  xx.append(x);ww.append(width);yy.append(issued);coord.append((method,x,width,issued,int(pg.issued.sum()),int(pg.wrong.sum()),int(pg.n.sum())))
 ax[0].plot(xx,ww,color=c,marker=mark,ls=ls,lw=1.8,ms=4,label=method)
 ax[1].plot(xx,yy,color=c,marker=mark,ls=ls,lw=1.8,ms=4,label=method)
for a,title,y in zip(ax,['(a) Stage support','(b) Stop-on-certificate policy'],['Mean nonempty width','Issued fraction']):
 a.set_title(title,fontsize=10,weight='bold');a.set_xlabel('Maximum prefix queries');a.set_ylabel(y);a.set_xticks([0,1,2]);a.set_ylim(0,1);a.grid(axis='y',color='#d8d8d8');a.set_axisbelow(True);a.spines[['top','right']].set_visible(False);a.tick_params(labelsize=8)
fig.legend(*ax[0].get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.5,.01),ncol=4,frameon=False,fontsize=8)
fig.savefig(o/'information_frontier.pdf',bbox_inches='tight');plt.close(fig)
pd.DataFrame(coord,columns=['method','budget','mean_nonempty_width','issued_fraction','issued','wrong','n']).to_csv(o/'figure_values.csv',index=False)
