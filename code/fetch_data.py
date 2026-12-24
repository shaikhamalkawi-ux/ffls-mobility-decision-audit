from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from io import BytesIO
import hashlib
root=Path(__file__).resolve().parents[1]
url='https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip'
blob=urlopen(url,timeout=60).read()
assert hashlib.sha256(blob).hexdigest()=='b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401'
data=ZipFile(BytesIO(blob)).read('day.csv')
assert hashlib.sha256(data).hexdigest()=='a6bcf826782d3c0fbfdcbeead17cd0884185a0dafe8ff10cd48a874ee7ba18be'
(root/'data').mkdir(exist_ok=True);(root/'data'/'day.csv').write_bytes(data)
print('Verified original UCI archive and day.csv.')
