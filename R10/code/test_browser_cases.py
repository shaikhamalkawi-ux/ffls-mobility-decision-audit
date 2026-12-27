"""Optional browser smoke test; run with Playwright and Chromium installed."""
import argparse, functools, http.server, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

p=argparse.ArgumentParser();p.add_argument('--app',type=Path,required=True);p.add_argument('--qa',type=Path,required=True);p.add_argument('--executable',default='/usr/bin/chromium');a=p.parse_args()
a.qa.mkdir(parents=True,exist_ok=True)
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(a.app)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/r10_cases.html'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=a.executable,args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1180,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url);page.locator('#content').wait_for(state='visible')
    assert page.locator('#status').inner_text().startswith('Defer')
    assert page.locator('#actual').is_disabled()
    assert page.locator('#verification').is_hidden()
    page.locator('#reveal').click()
    assert 'above' in page.locator('#status').inner_text();assert '54.8%' in page.locator('#bounds').inner_text()
    assert 'defer' in page.locator('#comparison').inner_text()
    page.locator('#actual').click();assert '73.8%' in page.locator('#verification').inner_text()
    page.screenshot(path=str(a.qa/'gb_desktop.png'),full_page=True)
    page.select_option('#case','1');assert page.locator('#verification').is_hidden();assert page.locator('#status').inner_text().startswith('Defer')
    page.locator('#reveal').click();assert 'below' in page.locator('#status').inner_text();assert '74.7%' in page.locator('#bounds').inner_text()
    page.locator('#actual').click();assert '62.2%' in page.locator('#verification').inner_text()
    page.set_viewport_size({'width':375,'height':812});page.screenshot(path=str(a.qa/'chicago_mobile.png'),full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    page.locator('#reset').click();assert page.locator('#actual').is_disabled();assert page.locator('#status').inner_text().startswith('Defer')
    assert not errors,errors
    b.close()
server.shutdown()
print('PASS: both real case flows, conditional directions, observed outcomes, source links, restart, mobile overflow; no JavaScript page errors.')
