import argparse,json
from pathlib import Path
from . import certificate,trace,__version__
p=argparse.ArgumentParser(description="Domain-independent sharp class-share certificate")
p.add_argument("input",nargs="?",help="JSON file with case or list of cases")
p.add_argument("--version",action="version",version=__version__)
a=p.parse_args()
if not a.input:p.error("JSON input required")
def run(c):
    if "prefix" in c:return {"name":c.get("name","custom"),"stages":trace(c)}
    keys=("lower","upper","total","prefix_total","target","threshold")
    v=certificate(c["lower"],c["upper"],c["total"],c["prefix_total"],{int(k):v for k,v in c.get("observed",{}).items()},c["target"],c["threshold"])
    return {"name":c.get("name","custom"),**v.as_dict()}
x=json.loads(Path(a.input).read_text())
print(json.dumps([run(c) for c in x] if isinstance(x,list) else run(x),indent=2,allow_nan=False))
