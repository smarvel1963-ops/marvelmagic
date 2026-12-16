# test_update.py - the big green Update button (Scott 12/15). Save to: C:\MarvelApps\marvelmagic\tests\test_update.py
# No button while the copy is current; a newer index.html shows it at the very top (TV, PC, phone), the remote can reach it, and a tap reloads.
import sys
from smoke_test import serve, SIZES
from playwright.sync_api import sync_playwright
httpd, port = serve(); url = f'http://127.0.0.1:{port}/index.html'; bad = []
def ok(n, v, x=''):
    print(('PASS ' if v else 'FAIL ') + n, '' if v else x); v or bad.append(n)
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, (w, h) in SIZES.items():
        g = b.new_page(viewport={'width': w, 'height': h}); errs = []; g.on('pageerror', lambda e: errs.append(str(e))); g.goto(url); g.wait_for_timeout(5000)
        g.evaluate('checkForUpdate()'); g.wait_for_timeout(800); ok(name + ': no button on the current version', g.query_selector('#updBar') is None)
        g.route('**/index.html?v=*', lambda r: r.fulfill(status=200, content_type='text/html', body='<html>a newer copy</html>')); g.evaluate('checkForUpdate()'); g.wait_for_selector('#updBar button', timeout=5000)
        for y in (0, 600):
            g.evaluate(f'window.scrollTo(0,{y})'); g.wait_for_timeout(200)
            top = g.evaluate("""() => { const b = document.querySelector('#updBar button'), r = b.getBoundingClientRect(); return [r.top, r.height, document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === b]; }""")
            ok(f'{name}: on top and tappable, scrolled {y}', 0 <= top[0] < 20 and top[1] >= 44 and top[2], top)
        ok(name + ': the remote can reach it', g.evaluate("focusables().includes(document.querySelector('#updBar button'))"))
        ok(name + ': page is not wider', g.evaluate('document.documentElement.scrollWidth') <= w + 1, g.evaluate('document.documentElement.scrollWidth'))
        g.evaluate('window.scrollTo(0,0)'); g.screenshot(path=f'tests/shots/update_{name}.png')
        with g.expect_navigation(): g.click('#updBar button')
        g.wait_for_timeout(1500); ok(name + ': a tap reloads and the button is gone', g.query_selector('#updBar') is None); ok(name + ': no page errors', not errs, errs[:2]); g.close()
    b.close()
httpd.shutdown(); print('ALL PASS' if not bad else f'{len(bad)} FAILED'); sys.exit(bool(bad))
