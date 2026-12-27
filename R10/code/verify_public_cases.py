"""Reproduce two R10 certificates without private data or numerical dependencies."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'toolkit'/'src'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"toolkit"/"src"))
from ffls_frontier import certificate
def verify(path):
    d=json.loads(Path(path).read_text());n=0;err=0
    for c in d['cases']:
        for s in [*c['stages'],c['fixed_after_query']]:
            r=certificate(s['lower'],s['upper'],s['total'],1.,{int(k):v for k,v in s['known_prefix_ratios'].items()},c['target_index'],c['threshold'])
            assert r.decision==s['action']
            e=max(abs(r.lower-s['interval'][0]),abs(r.upper-s['interval'][1]));assert e<1e-10;err=max(err,e)
            n+=2
        assert c['actual_target']/c['actual_total']==c['actual_share']
        assert abs(c['queried_target_prefix']/c['prefix_total']-c['stages'][1]['known_prefix_ratios']['1'])<1e-12
        assert c['stages'][0]['action']=='defer' and c['fixed_after_query']['action']=='defer'
        lo,hi=c['stages'][1]['interval'];assert lo<=c['actual_share']<=hi
        assert c['stages'][1]['action']==('above' if c['actual_share']>=c['threshold'] else 'below')
    print(json.dumps({'cases':len(d['cases']),'public_python_endpoint_checks':n,'max_endpoint_error':err},indent=2))
if __name__=='__main__':verify(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'results'/'r10_cases.json')
