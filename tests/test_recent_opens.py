# test_recent_opens.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_recent_opens.py
# Recently opened (Scott 12/05: "yes add it" - a movie "goes to wrong streaming service" on the Fire TV and he can't recall which):
# every Watch press is kept (title, the service its card showed, the service it was sent to, the link), newest first, last 10, and
# Settings shows them; a press that is refused ("not on your services") is kept too.
# Run:  python tests\test_recent_opens.py     (exit 0 = pass)
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_test import serve

FAILS = []
def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  {extra}"))
    if not ok: FAILS.append(name)

SVC = "['Netflix','Hulu','Prime Video','Peacock']"
SEED = f"localStorage.setItem('mm_mine', JSON.stringify({SVC})); localStorage.setItem('mm_setup', JSON.stringify({SVC})); localStorage.setItem('mm_tipster', JSON.stringify({{on:false}}));"

def main():
    httpd, port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1672, "height": 941}); ctx.add_init_script(SEED)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1500)
        pg.evaluate("window.open = () => null; ['Netflix', 'Hulu', 'Prime Video', 'Peacock'].forEach(markReady)")   # no real tabs; services already checked on this device
        # a movie on one of your services: logged with its own page
        r = pg.evaluate("""(() => { openIt({ title: 'Test Movie One', svc: 'Netflix', exact: 'https://www.netflix.com/title/81212809' }); return load('recentOpens', []); })()""")
        check("a Watch press is kept", len(r) == 1 and r[0]["title"] == "Test Movie One" and r[0]["card"] == "Netflix" and r[0]["svc"] == "Netflix" and "/title/81212809" in r[0]["url"], r[:1])
        # a card naming a service you don't have, with no way on yours: refused, and kept as refused
        r = pg.evaluate("""(() => { const b = document.getElementById('back'); if (b.open) b.close(); openIt({ title: 'Test Movie Two', svc: 'Disney+', exact: 'https://www.disneyplus.com/browse/entity-x' }); if (b.open) b.close(); return load('recentOpens', []); })()""")
        check("a refused press is kept as 'not on your services'", r[0]["title"] == "Test Movie Two" and r[0]["how"] == "not on your services", r[:1])
        # the card's service is the one shown at the press, even when Watch switches to your service
        r = pg.evaluate("""(() => { openIt({ title: 'Test Movie Three', svc: 'Disney+', exact: 'https://www.disneyplus.com/browse/entity-y', options: [{ svc: 'Hulu', url: 'https://www.hulu.com/movie/test-3' }] }); return load('recentOpens', []); })()""")
        check("card vs sent-to both kept when Watch switches service", r[0]["title"] == "Test Movie Three" and r[0]["card"] == "Disney+" and r[0]["svc"] == "Hulu" and "/movie/test-3" in r[0]["url"], r[:1])
        # only the last 10, newest first
        r = pg.evaluate("""(() => { for (let i = 0; i < 12; i++) openIt({ title: 'Many ' + i, svc: 'Netflix', exact: 'https://www.netflix.com/title/' + (100 + i) }); return load('recentOpens', []).map(e => e.title); })()""")
        check("only the last 10, newest first", len(r) == 10 and r[0] == "Many 11" and r[-1] == "Many 2", r)
        # Settings shows them, and marks a switched one
        pg.evaluate("openIt({ title: 'Test Movie Three', svc: 'Disney+', exact: 'https://www.disneyplus.com/browse/entity-y', options: [{ svc: 'Hulu', url: 'https://www.hulu.com/movie/test-3' }] }); showTab(10)"); pg.wait_for_timeout(800)
        t = pg.evaluate("(() => { const h = [...document.querySelectorAll('.stbox h3')].find(h => /Recently opened/.test(h.textContent)); return h ? h.parentElement.innerText : ''; })()")
        check("Settings shows Recently opened with card and sent-to", "Test Movie Three" in t and "card: Disney+" in t and "sent to: Hulu" in t and "⚠" in t, t[:200])
        check("no page errors", not errs, errs[:2])
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
