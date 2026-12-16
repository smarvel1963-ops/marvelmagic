# test_appsend.py - the list of all our apps to send (Scott 12/16). Save to: C:\MarvelApps\marvelmagic\tests\test_appsend.py
# Last box in Settings on a phone and a PC, not on a TV. Uses the shared file from C:\MarvelApps\dayhub (live it is /dayhub/appsend.js).
import sys
from pathlib import Path
from smoke_test import serve, ROOT
from playwright.sync_api import sync_playwright
httpd, port = serve(); url = f'http://127.0.0.1:{port}/index.html'; bad = []; SRC = (ROOT.parent / 'dayhub' / 'appsend.js').read_text(encoding='utf-8')
def ok(n, v, x=''):
    print(('PASS ' if v else 'FAIL ') + n, '' if v else x); v or bad.append(n)
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h, tv in (('phone', 390, 844, False), ('pc', 1500, 900, False), ('tv', 1672, 941, True)):
        g = b.new_page(viewport={'width': w, 'height': h}, **({'user_agent': 'Mozilla/5.0 (Linux; Android 9; AFTMM) Chrome/120'} if tv else {})); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
        g.route('**/dayhub/appsend.js', lambda r: r.fulfill(status=200, content_type='text/javascript; charset=utf-8', body=SRC)); g.goto(url); g.wait_for_timeout(4000)
        g.evaluate('S.tab = 10; draw()'); g.wait_for_timeout(800); row = g.query_selector('[data-asopen]')
        if tv: ok('tv: no list on a TV', row is None and 'Our apps' not in g.inner_text('main'))
        else:
            ok(name + ': it is the last box in Settings', g.evaluate("() => { const x = [...document.querySelectorAll('.stbox')]; return !!x.length && !!x[x.length - 1].querySelector('[data-asopen]'); }"))
            row.scroll_into_view_if_needed(); g.screenshot(path=f'tests/shots/appsend_row_{name}.png'); row.click(); g.wait_for_selector('dialog.as-dlg'); g.wait_for_timeout(500)
            ok(name + ': every app, Marvel Magic first', g.evaluate("() => { const l = [...document.querySelectorAll('dialog.as-dlg [data-asgo]')].map(x => x.dataset.asgo); return l.length === appSend.apps.length && l[0] === 'marvelmagic' && l.includes('collectionhub'); }"))
            g.screenshot(path=f'tests/shots/appsend_{name}.png'); g.click('[data-asclose]'); g.wait_for_timeout(400); ok(name + ': closes', g.query_selector('dialog.as-dlg') is None)
            ok(name + ': page is not wider', g.evaluate('document.documentElement.scrollWidth') <= w + 1)
        ok(name + ': no page errors', not errs, errs[:2]); g.close()
    b.close()
httpd.shutdown(); print('ALL PASS' if not bad else f'{len(bad)} FAILED'); sys.exit(bool(bad))
