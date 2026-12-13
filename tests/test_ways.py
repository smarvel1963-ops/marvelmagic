# test_ways.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_ways.py
# Scott 12/13: "the channel finders dont always match or show you all the places a game or movie is on and it should always go to
# live subscriptions or let you pic which one". Checks allWays (every place, your live TV first), the Watch routing (one live package ->
# straight there; several ways -> the picker; a game now reaches Sling / YouTube TV, not just the network's app) and the dock's Also on.
# Run:  python tests\test_ways.py   (exit 0 = pass)
import sys
from playwright.sync_api import sync_playwright
from smoke_test import serve

fails = []
def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else "  " + str(extra)[:300]))
    if not ok: fails.append(name)

httpd, port = serve()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1672, "height": 941})
    pg.goto(f"http://127.0.0.1:{port}/index.html"); pg.wait_for_timeout(2500)
    pg.evaluate("""() => { window.__opened = []; window.openWin = (u, svc) => window.__opened.push([svc, u]); }""")
    # a TNT game, household has Sling Orange + HBO Max
    r = pg.evaluate("""() => { S.mine = ['Sling Orange', 'HBO Max']; const g = { title: 'Lakers at Celtics', sport: true, tv: ['TNT'], options: optsFor(['TNT']) };
      return allWays(g).map(o => o.svc); }""")
    check("TNT game lists the live packages that carry TNT, not just HBO Max", "Sling Orange" in r and "HBO Max" in r and "YouTube TV" in r, r)
    check("your live package is first", r[0] == "Sling Orange", r)
    r = pg.evaluate("""() => { __opened = []; S.mine = ['Sling Orange', 'HBO Max']; openNow({ title: 'Lakers at Celtics', sport: true, tv: ['TNT'], options: optsFor(['TNT']), svc: 'HBO Max' }, null);
      return __opened; }""")
    check("Watch on the game opens your live package (Sling), not HBO Max", r and r[0][0] == "Sling Orange" and "watch.sling.com/1/channel/" in r[0][1], r)
    r = pg.evaluate("""() => { __opened = []; S.mine = ['Sling Orange', 'YouTube TV']; openNow({ title: 'Game', sport: true, tv: ['ESPN'], options: optsFor(['ESPN']), svc: 'ESPN' }, null);
      const b = document.getElementById('back'); const t = b.open ? b.innerText : ''; if (b.open) b.close(); return [__opened.length, t]; }""")
    check("two live packages carry it -> you pick, live ones marked", r[0] == 0 and "Sling Orange" in r[1] and "YouTube TV" in r[1] and "live TV" in r[1], r)
    r = pg.evaluate("""() => { __opened = []; S.mine = ['Netflix', 'Hulu']; openNow({ title: 'Some Movie', exact: 'https://www.netflix.com/title/1', svc: 'Netflix',
      options: [{ svc: 'Netflix', url: 'https://www.netflix.com/title/1' }, { svc: 'Hulu', url: 'https://www.hulu.com/movie/x' }, { svc: 'Prime Video', url: 'https://www.amazon.com/x' }] }, null);
      return __opened; }""")
    check("on-demand movie opens the service the card names", r and r[0][0] == "Netflix" and "netflix.com/title/1" in r[0][1], r)
    r = pg.evaluate("""() => { __opened = []; S.mine = ['Hulu', 'Peacock']; openNow({ title: 'Some Movie', svc: 'Prime Video', exact: 'https://www.amazon.com/x',
      options: [{ svc: 'Prime Video', url: 'https://www.amazon.com/x' }, { svc: 'Hulu', url: 'https://www.hulu.com/movie/x' }, { svc: 'Peacock', url: 'https://www.peacocktv.com/watch/x' }] }, null);
      const b = document.getElementById('back'); const t = b.open ? b.innerText : ''; if (b.open) b.close(); return [__opened.length, t]; }""")
    check("card names a service you don't have, 2 of yours have it -> picker, with Also on", r[0] == 0 and "Hulu" in r[1] and "Peacock" in r[1] and "Also on (not yours): Prime Video" in r[1], r)
    r = pg.evaluate("""() => { S.mine = ['Hulu']; return whereRow({ title: 'M', options: [{ svc: 'Hulu', url: 'https://www.hulu.com/movie/x' }, { svc: 'Netflix', url: 'https://www.netflix.com/title/1' }] }); }""")
    check("dock row shows yours to click + every other place", "Hulu ✓" in r and "Also on: Netflix" in r, r)
    b.close()
httpd.shutdown()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
