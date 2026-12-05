# test_guide_views.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_guide_views.py
# My Channels (Scott 12/05 "just go down list" - 2.0 plan #3): favorite channels first in the Live TV Guide, and one view at a time -
# All, Favorites, Sports, Movies, News, Kids, Free TV. ☆ Favorite in the guide's top panel adds / removes a channel; both are kept.
# Run:  python tests\test_guide_views.py     (exit 0 = pass)    Screenshot: tests\shots\guide_views.png
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_test import serve

FAILS = []
def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  {extra}"))
    if not ok: FAILS.append(name)

SVC = "['YouTube TV','Netflix','Peacock']"
SEED = f"localStorage.setItem('mm_mine', JSON.stringify({SVC})); localStorage.setItem('mm_setup', JSON.stringify({SVC})); localStorage.setItem('mm_tipster', JSON.stringify({{on:false}}));"
SHOTS = Path(__file__).resolve().parent / "shots"
ROWS = "[...document.querySelectorAll('#ggrid .chcol .chn')].map(e => e.textContent.replace('★', '').trim())"

def main():
    SHOTS.mkdir(exist_ok=True)
    httpd, port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1672, "height": 941}); ctx.add_init_script(SEED)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1500)
        pg.evaluate("showTab(0)"); pg.wait_for_function("document.querySelectorAll('#ggrid .row').length > 5", timeout=40000); pg.wait_for_timeout(500)
        check("the view buttons show", pg.evaluate("document.querySelectorAll('[data-gview]').length") == 7)
        all_rows = pg.evaluate(ROWS)
        # News view: only news channels
        pg.evaluate("document.querySelector('[data-gview=\"news\"]').click()"); pg.wait_for_timeout(300)
        news = pg.evaluate(ROWS)
        check("News shows only news channels", len(news) > 0 and all(pg.evaluate(f"netCat({n!r}, [])") == "news" for n in news), news)
        check("the view stays highlighted after the click", pg.evaluate("document.activeElement && document.activeElement.dataset.gview === 'news'"))
        # Sports view
        pg.evaluate("document.querySelector('[data-gview=\"sports\"]').click()"); pg.wait_for_timeout(300)
        sp = pg.evaluate(ROWS)
        check("Sports shows sports channels", len(sp) > 0 and "CNN" not in sp, sp)
        # Favorites: none yet = a plain note
        pg.evaluate("document.querySelector('[data-gview=\"fav\"]').click()"); pg.wait_for_timeout(300)
        check("Favorites with none: a note, no grid", pg.evaluate("!document.getElementById('ggrid') && !!document.querySelector('.gvnone')"))
        # back to All, favorite a channel from the top panel -> it goes first, starred, and kept
        pg.evaluate("document.querySelector('[data-gview=\"all\"]').click()"); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelectorAll('#ggrid .row')[4].querySelector('.track .cell').click()"); pg.wait_for_timeout(300)
        last = pg.evaluate("document.querySelector('[data-favch]').dataset.favch")
        pg.evaluate("document.querySelector('[data-favch]').click()"); pg.wait_for_timeout(300)
        rows = pg.evaluate(ROWS)
        check("a favorite channel goes first", rows and rows[0] == last, (last, rows[:3]))
        check("it shows a star", pg.evaluate("!!document.querySelector('#ggrid .chcol .chfav')"))
        check("favorites are kept", pg.evaluate("load('favCh', [])") == [last])
        pg.evaluate("document.querySelector('[data-gview=\"fav\"]').click()"); pg.wait_for_timeout(300)
        check("Favorites view shows it", pg.evaluate(ROWS) == [last], pg.evaluate(ROWS))
        pg.evaluate("document.querySelector('[data-gview=\"all\"]').click()"); pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / "guide_views.png"))
        # remote: Enter on a view button picks it
        pg.evaluate("document.querySelector('[data-gview=\"movies\"]').focus()"); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
        check("Enter on a view picks it (remote)", pg.evaluate("S.gView") == "movies")
        pg.evaluate("document.querySelector('[data-gview=\"all\"]').click()")
        check("no page errors", not errs, errs[:2])
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
