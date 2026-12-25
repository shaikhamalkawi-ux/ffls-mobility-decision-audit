"""Final assertions for data/experiment, and a human-readable reproducibility report."""
from pathlib import Path
from fractions import Fraction as F
import json,hashlib,pandas as pd, numpy as np
P=Path(__file__).resolve().parents[1];O=P/'results'
m=json.loads((O/'forecast_metadata.json').read_text());s=pd.read_csv(O/'forecast_summary.csv');d=pd.read_csv(O/'forecast_decisions.csv');w=pd.read_csv(O/'forecast_weekly.csv');t=pd.read_csv(O/'forecast_totals.csv');match=pd.read_csv(O/'forecast_matched.csv')
check={}
def rec(key,ok):assert ok,key;check[key]=bool(ok)
rec('nine expected origin-target pairs',len(m)==9 and len({(x['origin'],x['target'])for x in m})==9)
rec('five local networks',len([x for x in m if x['origin']==x['target']])==5)
rec('unique row key',not d.duplicated(['origin','target','week','method','nominal','threshold']).any())
rec('all decision labels valid',set(d.decision)<={'above','below','defer'})
rec('no issue when not admitted',((d.admitted==1)|(d.decision=='defer')).all())
rec('wrong iff issue disagrees with observed',((d.error==1)==((d.decision!='defer')&(d.actual!=d.decision))).all())
rec('wrong implies missed share',((d.error==0)|(d.covered==0)).all())
rec('unconditional coverage reconciles forced full intervals', ((s.covered_admitted+s.n-s.admitted)==s.covered).all())
rec('every summary partitions decisions',((s.issued+s.defer)==s.n).all() and (s.errors<=s.issued).all())
rec('total error attribution',((s.error_total_in+s.error_total_out)==s.errors)[s.error_total_in.notna()].all())
rec('all budgets feasible by native issuance',((match.available==0)|((match.k>0)&(match.k<=match.native_issued))).all())
rec('no matched error count for unavailable',match.loc[match.available==0,'errors'].isna().all())
rec('fit-cal-test disjoint within source',not w.duplicated(['source','week']).any())
rec('dates strictly chronological',all(tuple(x['fit_dates'])[1]<x['cal_dates'][0] and x['cal_dates'][1]<x['test_dates'][0] or x['origin']!=x['target'] for x in m))
rec('target NYC all transfers same 2023 holdout',len({tuple(x['test_dates'])for x in m if x['target']=='NYC'})==1 and all(x['test_dates'][0].startswith('2023') for x in m if x['target']=='NYC'))
rec('pooled FFLS MAE exactly equals historical pooled share baseline',all(x['mae']['Pooled prior']==x['mae']['Forecast FFLS center (unclipped)'] for x in m))
rec('actual total not less than W',(t.observed_total>=t.weekday).all())
rec('total band lower bound >= observed weekdays',all(F(str(x))>=int(y)for x,y in zip(t.band90_lo,t.weekday)))
cross=json.loads((P/'data/nyc_cross_year_id_check.json').read_text());rec('no cross-year ride ID collision',cross['cross_year_intersection']==0)
ny=[]
for y in (2022,2023):
 a=json.loads((P/f'data/nyc_{y}_manifest.json').read_text());ny.append(a)
 rec(f'{y} year counts reconcile',a['raw_rows']==a['retained']+a['duplicate_removed']+sum(a['exclusions'].values()))
 rec(f'{y} all annual calendar days observed',a['observed_days']==365 and not a['missing_dates'])
 rec(f'{y} daily evidence sha256',hashlib.sha256((P/f'data/nyc_{y}_daily.csv').read_bytes()).hexdigest()==a['daily_sha256'])
 rec(f'{y} all twelve month members',len({x['expected_file_month']for x in a['files']})==12)
 rec(f'{y} daily counts reconcile',pd.read_csv(P/f'data/nyc_{y}_daily.csv')[['customer','subscriber']].to_numpy().sum()==a['retained'])
rec('both annual archive SHA match verified downloads',ny[0]['sha256']=='6ef907ab1737aba619d09549a1ac62604da1b5190c7defb4ab109084b2bcc1c9' and ny[1]['sha256']=='f5ac8d2b9556a4f18925569681d60e960eae44ce7e2999c74726c8e1ff706c07')
rec('R03 reproduction exact',json.loads((O/'r03_reference_check.json').read_text())['errors']==29)
n=next(x for x in m if x['origin']==x['target']=='NYC')
def summ(method,nom='9/10',o='NYC',t='NYC'):
 return s[(s.origin==o)&(s.target==t)&(s.method==method)&(s.nominal==nom)&(s.threshold=='3/4')].iloc[0]
p=summ('FFLS calibrated total s0.10 e0.10');r=summ('Direct ridge');ex=summ('FFLS forecast exact s0.10 e0.10','raw')
qa=json.loads((O/'forecast_qa.json').read_text())
rec('QA forecast row count',qa['decision_rows']==len(d))
q={'check_count':len(check),'checks':check,'n_unique_local_test_weeks':sum(x['test']for x in m if x['origin']==x['target']),'decision_rows':len(d),'nyc_test_weeks':n['test'],'nyc_raw':sum(x['raw_rows']for x in ny),'nyc_retained':sum(x['retained']for x in ny),'nyc_primary_issued':int(p.issued),'nyc_primary_errors':int(p.errors),'nyc_primary_admitted':int(p.admitted),'nyc_primary_share_cover':int(p.covered),'nyc_direct_ridge_issued':int(r.issued),'nyc_direct_ridge_errors':int(r.errors),'nyc_exact_forecast_issued':int(ex.issued),'nyc_exact_forecast_errors':int(ex.errors),'nyc_total_coverage90':n['total_coverage90'],'nyc_mae':n['mae'],'forecast_qa':qa}
(O/'release_qa.json').write_text(json.dumps(q,indent=2)+'\n')
print(json.dumps(q,indent=2))
