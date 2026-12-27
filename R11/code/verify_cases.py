"""R11 public replay. No historical raw inputs required."""
from pathlib import Path
import sys,json
base=Path(__file__).resolve().parents[1];sys.path[:0]=[str(base.parent/'toolkit'/'src'),str(base/'toolkit'/'src')]
from ffls_frontier import certificate
def verify():
 d=json.loads((base/'results'/'r11_cases.json').read_text());n=0;err=0.
 for c in d['cases']:
    for s in [*c['stages'],c['fixed_after_query']]:
        r=certificate(s['lower'],s['upper'],s['total'],1.,{int(k):v for k,v in s['known_prefix_ratios'].items()},c['target_index'],c['threshold'])
        assert r.decision==s['action'];e=max(abs(r.lower-s['interval'][0]),abs(r.upper-s['interval'][1]));assert e<1e-10;err=max(err,e);n+=2
    assert abs(c['actual_target']/c['actual_total']-c['actual_share'])<1e-12
    assert c['stages'][0]['action']=='defer'
    lo,hi=c['stages'][-1]['interval'];assert lo<=c['actual_share']<=hi
    if c['id']=='GB-2026':assert all(s['action']=='defer' for s in c['stages']) and lo<c['threshold']<hi
    else:assert c['stages'][-1]['action']==('above' if c['actual_share']>=c['threshold'] else 'below')
 print(json.dumps({'cases':len(d['cases']),'endpoint_comparisons':n,'max_endpoint_error':err,'passed':True},indent=2))
if __name__=='__main__':verify()
