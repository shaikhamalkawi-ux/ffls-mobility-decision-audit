"""Actual Chromium integration test for the static research app."""
import pathlib,threading,functools,json,os
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root/'docs')))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
errors=[];tests=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':1000})
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
 page.goto(url);page.wait_for_function("document.querySelector('#design').textContent.includes('103 held out')")
 assert 'MWh' in page.locator('#observedlabel').inner_text();assert 'reported wind' in page.locator('#sharelabel').inner_text();assert '1171.24' in page.locator('#conditioning').inner_text()
 assert '0/103' in page.locator('#whole').inner_text();assert '100.0%' in page.locator('#whole').inner_text()
 tests.append('Default GB weekly, energy units and severe ill-conditioning, 103 periods')
 page.select_option('#pair','forecast_GB-06UTC_to_GB-06UTC.json');page.wait_for_function("document.querySelector('#design').textContent.includes('1089 held out')")
 assert '00:00–06:00 UTC' in page.locator('#observedlabel').inner_text()
 assert 'Previous day' in page.locator('#single').inner_text();assert '6.85' in page.locator('#conditioning').inner_text()
 page.select_option('#threshold','13/20');page.select_option('#scale','0.05');page.select_option('#stress','0.10')
 assert '1089' in page.locator('#whole').inner_text()
 page.select_option('#week','1088');page.wait_for_function("document.querySelector('#week').selectedOptions[0].textContent==='2026-12-24'")
 tests.append('GB daily sensitivity controls, previous-day label, final 2026 observation')
 page.select_option('#pair','forecast_Chicago-2025_to_Chicago-2025.json');page.wait_for_function("document.querySelector('#design').textContent.includes('51 held out')")
 assert 'trips' in page.locator('#observedlabel').inner_text() and 'member' in page.locator('#sharelabel').inner_text()
 tests.append('Recent Chicago switches units and labels back to mobility')
 page.select_option('#pair','forecast_NYC_to_NYC.json');page.wait_for_function("document.querySelector('#design').textContent.includes('52 held out')")
 tests.append('Original NYC benchmark accessible')
 page.goto(url+'r04.html');page.wait_for_function("document.querySelector('#design').textContent.includes('52 held-out weeks')")
 assert page.locator('#pair option').count()==9;tests.append('Archived R04 page has original nine scenarios')
 browser.close()
srv.shutdown()
assert not errors,errors
out=dict(scope='local Chromium actual HTTP integration; not published-site test',tests=tests,errors=errors,passed=len(tests))
(root/'results'/'r05_app_local_test.json').write_text(json.dumps(out,indent=2));print(out)
