"""Verify R03 baseline directly from its original case-level decision CSV."""
import argparse,csv,json
from fractions import Fraction as F
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('r03_decisions',type=Path);a=p.parse_args()
rows=[]
for r in csv.DictReader(a.r03_decisions.open()):
 if r['pair'] not in ('DC_to_DC_pooled','Chicago_to_Chicago_pooled','Boston_to_Boston_pooled'):continue
 if F(r['coefficient_scale'])<=0 or F(r['rhs_stress'])<=0 or F(r['total_band'])!=0 or F(r['threshold'])!=F(3,4):continue
 rows.append(r)
issued=[r for r in rows if r['bandgate'] in ('above','below')]
wrong=[r for r in issued if r['bandgate']!=r['actual']]
k=lambda r:(r['pair'],r['week'])
d=dict(scenarios=len(rows),issues=len(issued),errors=len(wrong),unique_network_weeks=len({k(r)for r in rows}),weeks_with_any_issue=len({k(r)for r in issued}),weeks_with_any_error=len({k(r)for r in wrong}))
assert d==json.loads((Path(__file__).resolve().parents[1]/'results/r03_reference_check.json').read_text()),d
print(json.dumps(d,indent=2))
