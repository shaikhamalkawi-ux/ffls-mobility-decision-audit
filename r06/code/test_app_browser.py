from pathlib import Path
from playwright.sync_api import sync_playwright
from threading import Thread
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import functools,json,sys
R=Path(__file__).resolve().parents[1]
url=sys.argv[1] if len(sys.argv)>1 else None
server=None
if not url:
 server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=R/'docs'));Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/index.html'
errors=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage']);page=b.new_page(viewport={'width':1360,'height':950});page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(url,wait_until='networkidle',timeout=30000)
 page.wait_for_function("document.querySelector('#metrics').innerText.includes('366 / 726')")
 assert page.locator('#description').inner_text().startswith('Target: wind');assert page.locator('#method').input_value()=='Mass box'
 page.locator('#contract').select_option('Aggregate');page.wait_for_function("document.querySelector('#metrics').innerText.includes('0 / 726')")
 page.locator('#case').select_option('GB-2026');page.wait_for_function("document.querySelector('#metrics').innerText.includes('0 / 358')")
 page.locator('#contract').select_option('All-labelled');page.wait_for_function("document.querySelector('#metrics').innerText.includes('188 / 358')")
 page.locator('#level').select_option('0.95');page.wait_for_function("document.querySelector('#metrics').innerText.includes('158 / 358')")
 page.locator('#case').select_option('Chicago-2025');page.wait_for_function("document.querySelector('#description').innerText.includes('Friday close')")
 assert page.locator('#threshold').input_value()=='0.75';assert page.locator('#date option').count()==51
 page.locator('#date').select_option(index=10)
 with page.expect_download() as dl:page.locator('#download').click()
 assert dl.value.suggested_filename=='R06_Chicago-2025_All-labelled.csv'
 page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(250)
 assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1')
 page.screenshot(path=str(R/'results/r06_mobile_app.png'),full_page=True)
 b.close()
assert not errors,errors
out={'url':url,'verified':'FR 366/726; aggregate FR 0/726; aggregate GB2026 0/358; labelled GB2026 188/358, 95% 158/358; mobility selected, CSV download, mobile layout','errors':errors}
(R/'results'/('r06_live_app_test.json' if sys.argv[1:] else 'r06_local_app_test.json')).write_text(json.dumps(out,indent=2));print(out)
if server:server.shutdown()
