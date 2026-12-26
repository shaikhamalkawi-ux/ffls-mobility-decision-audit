"""Check authorized input files without redistributing or reading their contents beyond hashing."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
files=json.loads((root/'input_manifest.json').read_text())
bad=0
for r in files:
 p=root/r['path']
 ok=p.is_file() and p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 print(('OK     ' if ok else 'MISSING/DIFFERENT ')+r['path']);bad+=not ok
print(f'{len(files)-bad}/{len(files)} exact input files verified')
sys.exit(bool(bad))
