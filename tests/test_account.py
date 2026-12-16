# test_account.py - Privacy + account box: policy, Contact us, Delete my account (Scott 12/16). Save to: C:\MarvelApps\marvelmagic\tests\test_account.py
# A pretend Google sign-in and database (in the page only) record every delete, so nothing real is touched.
import sys
from smoke_test import serve, ROOT
from playwright.sync_api import sync_playwright
httpd, port = serve(); base = f'http://127.0.0.1:{port}/'; bad = []
FAKE = r"""
(() => { const DB = window.__DB = { 'users/u1': { mine: ['Netflix'], list: [] }, 'toplists/u1': { name: 'A' }, 'households/u1': { owner: 'u1', members: [{ name: 'Pat', email: 'pat@example.test' }], memberEmails: ['pat@example.test'], devices: {} },
  'households/u1/profiles/owner': { x: 1 }, 'households/u1/profiles/m1': { x: 1 }, 'users/u2': { mine: [] }, 'households/u2': { owner: 'u2', memberEmails: [] } };
 window.__log = []; window.__sets = []; let cb = null;
 const snap = p => ({ exists: !!DB[p], id: p.split('/').pop(), data: () => DB[p], metadata: { hasPendingWrites: false }, ref: doc(p) });
 const doc = p => ({ get: async () => snap(p), set: async (v) => { __sets.push(p); DB[p] = v; }, update: async () => {}, delete: async () => { if (window.__fail === p) { window.__fail = ''; throw { code: 'unavailable' }; } __log.push('del ' + p); delete DB[p]; }, onSnapshot: () => () => {}, collection: n => col(p + '/' + n) });
 const col = p => { const q = { doc: i => doc(p + '/' + i), where: () => q, limit: () => q, orderBy: () => q, get: async () => { const d = Object.keys(DB).filter(k => k.startsWith(p + '/') && k.slice(p.length + 1).indexOf('/') < 0).map(snap); return { docs: d, empty: !d.length }; } }; return q; };
 const user = { uid: 'u1', email: 'a@example.test', displayName: 'Ann Lee', emailVerified: true, isAnonymous: false, reauthenticateWithPopup: async () => { if (window.__noauth) throw { code: 'auth/popup-closed-by-user' }; __log.push('reauth'); }, delete: async () => { __log.push('user gone'); cb(null); } };
 const auth = () => ({ onAuthStateChanged: f => { cb = f; setTimeout(() => f(localStorage.getItem('t_out') ? null : user), 50); }, signOut() {} }); auth.GoogleAuthProvider = function () {};
 const firestore = () => ({ collection: col }); firestore.FieldValue = { serverTimestamp: () => 0, increment: () => 0 };
 window.firebase = { initializeApp() {}, auth, firestore }; })();
"""
def ok(n, v, x=''):
    print(('PASS ' if v else 'FAIL ') + n, '' if v else x); v or bad.append(n)
def page(b, w, h, setup=''):
    c = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e)))
    g.route('**/firebase-*-compat.js', lambda r: r.fulfill(status=200, content_type='text/javascript', body=FAKE if 'app-compat' in r.request.url else ''))
    g.route('https://script.google.com/**', lambda r: r.abort()); g.add_init_script(setup); g.goto(base + 'index.html'); g.wait_for_timeout(3500); g.evaluate('S.tab = 10; draw()'); g.wait_for_timeout(500); return g
BOX = "[...document.querySelectorAll('.stbox')].find(x => /Privacy/.test(x.querySelector('h3').textContent))"
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h in (('phone', 390, 844), ('pc', 1500, 900)):
        g = page(b, w, h); t = g.evaluate(BOX + '.innerText')
        ok(name + ': policy, contact and delete are in Settings', all(x in t for x in ('Privacy policy', 'Contact us', 'Delete my account')), t)
        ok(name + ': Contact us opens a filled-in email', 'mailto:smarvel1963@gmail.com?subject=Marvel%20Magic%20help' in g.evaluate(BOX + '.innerHTML'))
        g.click('[data-acctdel]'); g.wait_for_timeout(300); ok(name + ': locked until DELETE is typed', g.is_disabled('[data-acctgo]')); g.fill('#acctword', 'delet'); ok(name + ': a near miss stays locked', g.is_disabled('[data-acctgo]'))
        g.fill('#acctword', 'delete'); ok(name + ': opens after typing it', g.is_enabled('[data-acctgo]')); g.screenshot(path=f'tests/shots/account_{name}.png')
        ok(name + ': page is not wider', g.evaluate('document.documentElement.scrollWidth') <= w + 1); g.click('[data-acctno]'); g.wait_for_timeout(200)
        ok(name + ': Keep it deletes nothing', g.evaluate('__log.length') == 0 and g.query_selector('#acctdlg') is None)
        g.evaluate(BOX + ".scrollIntoView({block:'center'})"); g.screenshot(path=f'tests/shots/account_box_{name}.png'); ok(name + ': no page errors', not g.errs, g.errs[:2]); g.context.close()
    g = page(b, 390, 844); go = lambda: (g.click('[data-acctgo]'), g.wait_for_timeout(700))
    g.evaluate("localStorage.setItem('mm.trialStart', '123'); window.__noauth = 1"); g.click('[data-acctdel]'); g.fill('#acctword', 'DELETE'); go()
    ok('Google says no: nothing is deleted', g.evaluate('__log.length') == 0 and 'Nothing was deleted' in g.inner_text('#acctmsg'))
    g.evaluate("window.__noauth = 0; window.__fail = 'households/u1'"); go(); ok('a failure part way says so', 'stopped part way' in g.inner_text('#acctmsg'), g.inner_text('#acctmsg')); ok('the sign-in is still there to finish with', 'user gone' not in g.evaluate('__log'))
    n = g.evaluate('__sets.length'); go(); left = g.evaluate('Object.keys(__DB)')
    ok('everything of theirs is gone, others untouched', sorted(left) == ['households/u2', 'users/u2'], left); ok('the sign-in goes last', g.evaluate('__log').pop() == 'user gone')
    g.evaluate("S.list = [{ id: 1, name: 'x' }]; queueSync(); pushCloud()"); g.wait_for_timeout(2500); ok('nothing is saved back', g.evaluate('__sets.length') == n and 'users/u1' not in g.evaluate('Object.keys(__DB)'))
    ok('it says done', 'Your account is deleted' in g.inner_text('#acctdlg')); ls = g.evaluate('Object.keys(localStorage)'); ok('lists leave this device, the free days count stays', 'mm.trialStart' in ls and 'mm_mine' not in ls, ls)
    g.click('[data-acctdone]'); g.wait_for_timeout(1500); ok('no page errors', not g.errs, g.errs[:2]); g.context.close()
    g = page(b, 390, 844, "localStorage.setItem('t_out', '1')"); ok('signed out: no delete button, says why', g.query_selector('[data-acctdel]') is None and 'Not signed in' in g.evaluate(BOX + '.innerText')); g.context.close()
    g = page(b, 1672, 941, "window.MMNative = { has: () => false, open() {}, platform: () => 'firetv' }"); t = g.evaluate(BOX + '.innerText'); ok('TV app: policy and address, delete on a phone', 'smarvel1963@gmail.com' in t and 'on a phone or computer' in t and g.query_selector('[data-acctdel]') is None, t); g.context.close()
    g = b.new_page(viewport={'width': 390, 'height': 844}); g.goto(base + 'privacy.html'); t = g.inner_text('main'); ok('policy says how to delete', 'Privacy & account, then Delete my account' in t and 'December 16, 2026' in t); ok('policy fits a phone', g.evaluate('document.documentElement.scrollWidth') <= 391); g.screenshot(path='tests/shots/privacy_phone.png', full_page=True)
    b.close()
httpd.shutdown(); print('ALL PASS' if not bad else f'{len(bad)} FAILED'); sys.exit(bool(bad))
