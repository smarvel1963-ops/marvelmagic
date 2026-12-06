# test_sub_saver.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_sub_saver.py
# Subscription Saver (Scott 12/05 "next" / "just go down list" - 2.0 plan #4): Settings shows each paid service with its price, opens, last
# used and a verdict; barely used (30+ days) adds up to "could save"; Watch Later titles on a service are shown; free services at $0;
# hidden with the Kids Lock on; nothing cancels from here (Manage = the service's own account page).
# Run:  python tests\test_sub_saver.py     (exit 0 = pass)    Screenshot: tests\shots\sub_saver.png
import sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_test import serve

FAILS = []
def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  {extra}"))
    if not ok: FAILS.append(name)

NOW = int(time.time() * 1000); D = 86400000
SVC = "['Netflix','Hulu','Peacock','Tubi']"
SEED = (f"localStorage.setItem('mm_mine', JSON.stringify({SVC})); localStorage.setItem('mm_setup', JSON.stringify({SVC})); localStorage.setItem('mm_tipster', JSON.stringify({{on:false}}));"
        f"localStorage.setItem('mm_opens', JSON.stringify({{Netflix: 12, Hulu: 2, Peacock: 1}}));"
        f"localStorage.setItem('mm_lastOpen', JSON.stringify({{Netflix: {NOW - 2 * D}, Hulu: {NOW - 45 * D}, Peacock: {NOW - 20 * D}}}));"
        f"localStorage.setItem('mm_svcSince', JSON.stringify({{Netflix: {NOW - 90 * D}, Hulu: {NOW - 90 * D}, Peacock: {NOW - 90 * D}}}));"
        "localStorage.setItem('mm_later', JSON.stringify([{k:'a',title:'Saved One',svc:'Hulu'},{k:'b',title:'Saved Two',svc:'Netflix'}]));")
SHOTS = Path(__file__).resolve().parent / "shots"
BOX = "(() => { const h = [...document.querySelectorAll('.stbox h3')].find(h => /Subscription Saver/.test(h.textContent)); return h ? h.parentElement.innerText.replace(/\\s+/g, ' ') : ''; })()"

def main():
    SHOTS.mkdir(exist_ok=True)
    httpd, port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1672, "height": 941}); ctx.add_init_script(SEED)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1500)
        pg.evaluate("showTab(10)"); pg.wait_for_timeout(800)
        t = pg.evaluate(BOX)
        price = pg.evaluate("[PRICE.Netflix, PRICE.Hulu, PRICE.Peacock]")
        check("Settings shows Subscription Saver", bool(t), t[:100])
        check("the monthly total is the paid services only", f"${sum(price):.2f}" in t, (t[:200], price))
        check("could save = the barely used one (Hulu, 45 days)", f"save about ${price[1]:.2f}" in t, t[:300])
        verdicts = pg.evaluate("[...document.querySelectorAll('.svrow')].map(r => [r.querySelector('b').textContent, r.querySelector('.svv').textContent])")
        check("verdicts: Hulu barely used first, Peacock not lately, Netflix using it", verdicts == [["Hulu", "💤 Barely used"], ["Peacock", "Not lately"], ["Netflix", "✓ Using it"]], verdicts)
        check("Watch Later titles on a service are shown", "1 on your Watch Later" in t)
        check("free services at $0", "Free, $0: Tubi" in t, t[-200:])
        check("Manage links go to each service's own page", pg.evaluate("[...document.querySelectorAll('.svrow a')].every(a => /^https:/.test(a.href) && a.target === '_blank')"))
        pg.evaluate("[...document.querySelectorAll('.stbox h3')].find(h => /Subscription Saver/.test(h.textContent)).scrollIntoView({block:'start'})")
        pg.screenshot(path=str(SHOTS / "sub_saver.png"))
        pg.evaluate("S.kidsLock = true; draw()"); pg.wait_for_timeout(300)
        kids = pg.evaluate("typeof kidsOn === 'function' && kidsOn()")
        if kids: check("hidden with the Kids Lock on", pg.evaluate(BOX) == "")
        check("no page errors", not errs, errs[:2])
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
