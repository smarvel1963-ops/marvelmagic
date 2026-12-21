# test_new_tv.py - New TV, same settings + Back to Marvel Magic (Scott 12/21: "when you back out of a stream, that always goes back to
# Marvel Magic no matter what" + "when you move to a new TV or new device, all the settings are not going with it for login to streaming").
# Save to: C:\MarvelApps\marvelmagic\tests\test_new_tv.py
# A pretend sign-in and database (in the page only, like test_account.py) - nothing real is touched. It honors set() with merge and
# mergeFields, so it can tell a write that keeps the owner's TV settings from one that wipes them.
# Run: python tests\test_new_tv.py (exit 0 = pass)
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_test import serve
from playwright.sync_api import sync_playwright

PREFS = {'mine': ['Netflix', 'Hulu', 'Sling Orange', 'Sling Blue'], 'setup': ['Netflix', 'Hulu'], 'rank': ['Hulu', 'Netflix'], 'svcSince': {'Hulu': 111},
         'svcRate': {'Netflix': 4}, 'svcRemindOff': True, 'favCh': ['ESPN', 'HGTV'], 'favAt': 5, 'offersOff': True}
FAKE = r"""
(() => { const DB = window.__DB = JSON.parse(localStorage.getItem('t_db') || '{}'); window.__writes = [];
 const clone = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v));
 const getPath = (o, f) => f.split('.').reduce((a, k) => a == null ? undefined : a[k], o);
 const setPath = (o, f, v) => { const ks = f.split('.'); let a = o; ks.slice(0, -1).forEach(k => { if (!a[k] || typeof a[k] !== 'object') a[k] = {}; a = a[k]; }); a[ks[ks.length - 1]] = clone(v); };
 const deep = (a, b) => { for (const [k, v] of Object.entries(b)) { if (v && typeof v === 'object' && !Array.isArray(v) && a[k] && typeof a[k] === 'object' && !Array.isArray(a[k])) deep(a[k], v); else a[k] = clone(v); } return a; };
 const snap = p => ({ exists: !!DB[p], id: p.split('/').pop(), data: () => clone(DB[p]), metadata: { hasPendingWrites: false } });
 const doc = p => ({ get: async () => snap(p), onSnapshot: () => () => {}, collection: c => col(p + '/' + c), delete: async () => { delete DB[p]; },
   update: async v => { if (!DB[p]) throw { code: 'not-found' }; for (const [k, x] of Object.entries(v)) setPath(DB[p], k, x); },
   set: async (v, o) => { if (window.__deny && window.__deny(p, v, o)) throw { code: 'permission-denied' }; __writes.push({ p, o: o || null, keys: Object.keys(v) });
     if (o && o.mergeFields) { DB[p] = DB[p] || {}; for (const f of o.mergeFields) setPath(DB[p], f, getPath(v, f)); } else if (o && o.merge) DB[p] = deep(DB[p] || {}, clone(v)); else DB[p] = clone(v); } });
 const col = p => { const q = { doc: i => doc(p + '/' + i), where: (f, op, val) => ({ limit: () => ({ get: async () => { const d = Object.keys(DB).filter(k => k.startsWith(p + '/') && k.slice(p.length + 1).indexOf('/') < 0 && (DB[k][f] || []).includes(val)).map(snap); return { docs: d, empty: !d.length }; } }) }), limit: () => q, orderBy: () => q,
   get: async () => { const d = Object.keys(DB).filter(k => k.startsWith(p + '/') && k.slice(p.length + 1).indexOf('/') < 0).map(snap); return { docs: d, empty: !d.length }; } }; return q; };
 const who = localStorage.getItem('t_user'); let cb = null;
 const user = who === 'tv' ? { uid: 'anonTV', isAnonymous: true } : who === 'owner' ? { uid: 'u1', email: 'owner@example.test', displayName: 'Scott Lee', emailVerified: true, isAnonymous: false } : null;
 const A = { currentUser: user, onAuthStateChanged: f => { cb = f; setTimeout(() => f(user), 50); }, signOut() {}, signInAnonymously: async () => { A.currentUser = { uid: 'anonNEW', isAnonymous: true }; } };
 const auth = () => A; auth.GoogleAuthProvider = function () {};
 const firestore = () => ({ collection: col }); firestore.FieldValue = { serverTimestamp: () => 0, increment: () => 0 };
 window.firebase = { initializeApp() {}, auth, firestore }; })();
"""
TV = "window.__opened = []; window.MMNative = { platform: () => 'firetv', has: s => !/Hulu|Sling/.test(s), open: (u, s) => __opened.push(s), version: () => '%s', checkUpdate() {}, memory: () => '{}'%s };"
TV18_OFF = TV % ('1.8', ", backHome: () => false, setupBackHome: () => { window.__setup = (window.__setup || 0) + 1; }")
TV18_ON = TV % ('1.8', ", backHome: () => true, setupBackHome() {}")
TV17 = TV % ('1.7', '')
bad = []
def ok(n, v, x=''):
    print(('  PASS  ' if v else '  FAIL  ') + n + ('' if v else '  ' + str(x)[:300])); v or bad.append(n)

def page(b, port, w, h, user=None, db=None, init='', local=None):
    c = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e)))
    c.route(lambda u: not u.startswith(f'http://127.0.0.1:{port}') and 'firebase' not in u, lambda r: r.abort())
    g.route('**/firebase-*-compat.js', lambda r: r.fulfill(status=200, content_type='text/javascript', body=FAKE if 'app-compat' in r.request.url else ''))
    pre = f"if (!sessionStorage.getItem('t_init')) {{ sessionStorage.setItem('t_init', '1'); localStorage.setItem('t_db', {json.dumps(json.dumps(db or {}))}); {'' if not user else f'localStorage.setItem(\'t_user\', {json.dumps(user)});'} "
    for k, v in (local or {}).items(): pre += f"localStorage.setItem({json.dumps(k)}, {json.dumps(json.dumps(v))}); "
    g.add_init_script(pre + '}' + init); g.goto(f'http://127.0.0.1:{port}/index.html', wait_until='domcontentloaded'); g.wait_for_timeout(2000); return g

def settings(g): g.evaluate('showTab(10)'); g.wait_for_timeout(300); return g.evaluate("(document.querySelector('.newtv') || {}).innerText || ''")

def main():
    httpd, port = serve(); house = {'owner': 'u1', 'ownerName': 'Scott', 'name': 'Scott’s household', 'members': [], 'memberEmails': [], 'services': ['Netflix', 'Peacock'], 'devices': {'anonTV': 'owner'}}
    with sync_playwright() as p:
        b = p.chromium.launch()
        # 1. a brand-new Fire TV (app 1.8, switch off): the checklist leads with bringing the settings over and the switch
        g = page(b, port, 1672, 941, init=TV18_OFF); t = settings(g)
        ok('new TV: Set up this TV box in Settings', 'Set up this TV' in t, t)
        ok('new TV: step 1 brings the settings from the phone', 'Bring your settings from your phone' in t and g.query_selector('.newtv [data-paircode]') is not None, t)
        ok('new TV: says Back to Marvel Magic is off and why', 'Back to Marvel Magic: off' in t and 'Fire TV home screen' in t, t)
        g.click('[data-tvbackhome]'); ok('Turn it on opens the switch (TV app 1.8)', g.evaluate('window.__setup') == 1)
        g.evaluate('showTab(7)'); g.wait_for_timeout(200); h = g.inner_text('#view')
        ok('new TV Home: "New TV? Bring your Marvel Magic here" (not "someone else\'s TV")', 'New TV? Bring your Marvel Magic here' in h and "someone else's TV" not in h, h[:200])
        g.screenshot(path='tests/shots/newtv_home.png'); ok('no page errors', not g.errs, g.errs[:2]); g.context.close()
        g = page(b, port, 1672, 941, init=TV18_ON); t = settings(g); ok('switch on: says so', 'Back to Marvel Magic: on' in t and g.query_selector('[data-tvbackhome]') is None, t); g.context.close()
        g = page(b, port, 1672, 941, init=TV17); t = settings(g); ok('TV app 1.7: the Accessibility steps instead', 'Accessibility › Marvel Magic › On' in t and 'force-stopped' in t, t); g.context.close()
        for name, w, h, init in (('phone', 390, 844, ''), ('computer', 1500, 900, '')):
            g = page(b, port, w, h, init=init); ok(f'{name}: no Set up this TV box', settings(g) == ''); ok(f'{name}: no page errors', not g.errs, g.errs[:2]); g.context.close()
        # 2. a TV set up with the code as the owner: everything comes over, the owner's ticks win (Peacock was unticked on the phone)
        db = {'households/u1': house, 'households/u1/profiles/owner': {'list': [{'id': 7, 'name': 'Show A'}], 'teams': [], 'prefs': PREFS}}
        g = page(b, port, 1672, 941, user='tv', db=db, init=TV18_ON, local={'mm_paired': {'hid': 'u1', 'pid': 'owner', 'name': 'Scott'}, 'mm_mine': ['Peacock']}); g.wait_for_timeout(500)
        st = g.evaluate("({ mine: S.mine, setup: S.setup, rank: S.rank, favCh: S.favCh, offers: offersOn(), remindOff: S.svcRemindOff, rate: S.svcRate, since: S.svcSince, list: S.list.map(x => x.name) })")
        ok("owner's TV: services are the owner's (unticked ones go)", st['mine'] == PREFS['mine'], st)
        ok('owner\'s TV: which services are set up, their order, hearts, dates come over', st['setup'] == PREFS['setup'] and st['rank'] == PREFS['rank'] and st['rate'] == PREFS['svcRate'] and st['since'].get('Hulu') == 111, st)
        ok("owner's TV: favorite channels, offers switch, reminder switch come over", st['favCh'] == PREFS['favCh'] and st['offers'] is False and st['remindOff'] is True, st)
        ok("owner's TV: lists still come over", st['list'] == ['Show A'], st)
        ok('kept on the TV for next time', json.loads(g.evaluate("localStorage.getItem('mm_setup')")) == PREFS['setup'] and json.loads(g.evaluate("localStorage.getItem('mm_favCh')")) == PREFS['favCh'])
        t = settings(g); ok("owner's TV: settings step done, names whose", 'Your settings are here' in t and 'Scott' in t, t)
        ok('apps step: one Sling, missing apps have a Get button', 'Get 2 apps on this TV' in t and '✓ Netflix' in t and t.count('Sling') == 1 and g.query_selector('[data-tvget="Hulu"]') is not None, t)
        g.click('[data-tvget="Hulu"]'); ok('Get Hulu asks the TV app (its store page)', g.evaluate('__opened') == ['Hulu'])
        g.screenshot(path='tests/shots/newtv_settings_paired.png', full_page=False)
        g.evaluate("S.list = [...S.list, { id: 8, name: 'Show B' }]; save('list', S.list)"); g.wait_for_timeout(1500); d = g.evaluate("__DB['households/u1/profiles/owner']")
        ok("the TV's list save keeps the owner's settings (mergeFields)", d.get('prefs', {}).get('mine') == PREFS['mine'] and [x['name'] for x in d['list']] == ['Show A', 'Show B'], d)
        g.evaluate("document.querySelector('[data-tab=\"0\"]') && 0; S.favCh = [...S.favCh, 'CNN']; save('favCh', S.favCh); favChanged()"); g.wait_for_timeout(300); d = g.evaluate("__DB['households/u1/profiles/owner']")
        ok('a channel starred on the TV goes back to the account', 'CNN' in d['prefs']['favCh'] and d['prefs']['favAt'] > 5 and d['prefs']['mine'] == PREFS['mine'], d.get('prefs'))
        g.evaluate("__DB['households/u1/profiles/owner'].prefs.mine = ['Netflix']; S.devAt = 0; mmResume()"); g.wait_for_timeout(500)
        ok("coming back from a show reads the owner's changes", g.evaluate('S.mine') == ['Netflix'])
        ok("...but keeps the TV's newer stars", 'CNN' in g.evaluate('S.favCh'))
        ok('no page errors', not g.errs, g.errs[:2]); g.context.close()
        # 2b. a kid's / member's TV: their lists, no owner settings
        db2 = {'households/u1': {**house, 'members': [{'id': 'k1', 'name': 'Sam', 'type': 'Kid'}], 'devices': {'anonTV': 'k1'}}, 'households/u1/profiles/k1': {'list': [], 'prefs': PREFS}}
        g = page(b, port, 1672, 941, user='tv', db=db2, init=TV18_ON, local={'mm_paired': {'hid': 'u1', 'pid': 'k1', 'name': 'Sam'}}); g.wait_for_timeout(500)
        ok("a kid's TV does not take owner settings", g.evaluate('S.setup') == [] and 'Peacock' in g.evaluate('S.mine')); ok('no page errors', not g.errs, g.errs[:2]); g.context.close()
        # 3. the owner's phone: settings go to the TV copy and to the account
        db3 = {'users/u1': {'mine': ['Netflix']}, 'households/u1': house, 'households/u1/profiles/owner': {'list': [], 'teams': []}}
        g = page(b, port, 390, 844, user='owner', db=db3); g.wait_for_timeout(1500)
        d = g.evaluate("__DB['households/u1/profiles/owner']"); ok('opening Marvel Magic gives a TV set up before today the settings', d.get('prefs', {}).get('mine') == ['Netflix'], d)
        g.evaluate("S.mine = ['Netflix', 'Hulu']; save('mine', S.mine); S.setup = ['Hulu']; save('setup', S.setup); S.favCh = ['HGTV']; save('favCh', S.favCh); favChanged(); save('offersOff', true)"); g.wait_for_timeout(3000)
        d = g.evaluate("__DB['households/u1/profiles/owner']"); u = g.evaluate("__DB['users/u1']")
        ok('ticking a service reaches the TV copy', d['prefs']['mine'] == ['Netflix', 'Hulu'] and d['prefs']['setup'] == ['Hulu'] and d['prefs']['favCh'] == ['HGTV'] and d['prefs']['offersOff'] is True, d.get('prefs'))
        ok('favorite channels + offers switch now follow the Google account too', u.get('favCh') == ['HGTV'] and u.get('offersOff') is True and u.get('favAt', 0) > 0, u)
        w = [x for x in g.evaluate('__writes') if x['p'] == 'households/u1/profiles/owner']
        ok('list writes never wipe the TV settings (mergeFields), settings are their own write', w and all(x['o'] and 'mergeFields' in x['o'] for x in w) and any(x['o']['mergeFields'] == ['prefs', 'prefsAt'] for x in w), w)
        ok('no page errors', not g.errs, g.errs[:2]); g.context.close()
        # 3b. if the database refuses the new settings write, the lists still save
        g = page(b, port, 390, 844, user='owner', db=db3, init="window.__deny = (p, v) => 'prefs' in v;"); g.wait_for_timeout(1200)
        g.evaluate("S.list = [{ id: 9, name: 'Show C' }]; save('list', S.list)"); g.wait_for_timeout(2600); d = g.evaluate("__DB['households/u1/profiles/owner']")
        ok('settings refused: the lists still reach the TV', [x['name'] for x in d['list']] == ['Show C'] and 'prefs' not in d, d); ok('no page errors', not g.errs, g.errs[:2]); g.context.close()
        # 4. scanning a new TV's QR with no household yet: one tap makes it and adds the TV (before: nothing happened)
        db4 = {'users/u1': {'mine': ['Netflix']}, 'pair/123456': {'anon': 'anonNEW', 'status': 'waiting'}}
        c = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e)))
        c.route(lambda u: not u.startswith(f'http://127.0.0.1:{port}') and 'firebase' not in u, lambda r: r.abort())
        g.route('**/firebase-*-compat.js', lambda r: r.fulfill(status=200, content_type='text/javascript', body=FAKE if 'app-compat' in r.request.url else ''))
        g.add_init_script(f"if (!sessionStorage.getItem('t_init')) {{ sessionStorage.setItem('t_init', '1'); localStorage.setItem('t_db', {json.dumps(json.dumps(db4))}); localStorage.setItem('t_user', 'owner'); }}")
        g.goto(f'http://127.0.0.1:{port}/index.html#pair=123456', wait_until='domcontentloaded'); g.wait_for_timeout(2500)
        dlg = g.evaluate("document.getElementById('back').open ? document.getElementById('back').innerText : ''")
        ok('no household: asks to add this TV (makes the household)', 'Add this TV' in dlg and 'makes your household' in dlg, dlg)
        g.on('dialog', lambda d: d.accept()); g.click('[data-pmk]'); g.wait_for_timeout(1200)
        ok('household made with the TV as mine', g.evaluate("(__DB['households/u1'] || {}).devices") == {'anonNEW': 'owner'})
        ok('the TV code is approved', g.evaluate("(__DB['pair/123456'] || {}).status") == 'approved')
        ok('the TV copy has my settings', g.evaluate("((__DB['households/u1/profiles/owner'] || {}).prefs || {}).mine") == ['Netflix'])
        ok('no page errors', not g.errs, g.errs[:2]); c.close()
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not bad else str(len(bad)) + ' FAILED'}"); sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
