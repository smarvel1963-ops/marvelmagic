# test_magic_score.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_magic_score.py
# Magic Score (Scott 12/05 "just go down list" - the 2.0 plan's #2): the bar under a picked movie or show shows each rating source on its
# own and named (TMDB for movies, TVmaze for shows), then Your match % and, with a household, Family match %. Never one blended number.
# Run:  python tests\test_magic_score.py     (exit 0 = pass)    Screenshot: tests\shots\magic_score.png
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
SEED = (f"localStorage.setItem('mm_mine', JSON.stringify({SVC})); localStorage.setItem('mm_setup', JSON.stringify({SVC})); localStorage.setItem('mm_tipster', JSON.stringify({{on:false}}));"
        "localStorage.setItem('mm_likes', JSON.stringify(['Comedy','Action']));")
SHOTS = Path(__file__).resolve().parent / "shots"
DOCK = "(() => { const d = document.getElementById('dock'); const m = d.querySelector('.mscore'); return { shown: !d.hidden, text: m ? m.innerText.replace(/\\s+/g, ' ') : '' }; })()"

def main():
    SHOTS.mkdir(exist_ok=True)
    httpd, port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1672, "height": 941}); ctx.add_init_script(SEED)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1500)
        pg.evaluate("showTab(BROWSE)"); pg.wait_for_function("document.querySelectorAll('#view [data-i]').length > 10", timeout=30000); pg.wait_for_timeout(500)
        # a movie from the lists: TMDB named, your match, no family (no household)
        pg.evaluate("(() => { const x = [...document.querySelectorAll('#view [data-i]')].map(e => items[+e.dataset.i]).find(x => x && x.rating && x.votes >= 50 && x.genres && x.genres.length); S.sel = x; draw(); })()"); pg.wait_for_timeout(200)
        d = pg.evaluate(DOCK)
        check("a movie: TMDB rating named with its count", d["shown"] and "TMDB" in d["text"] and "ratings" in d["text"], d)
        check("a movie: your match %", "your match" in d["text"], d)
        check("no household: no family match", "family match" not in d["text"], d)
        check("never a blended score (one source named per rating)", d["text"].count("★") == 1, d)
        # with a household: family match appears
        pg.evaluate("S.house = { members: [{ id: 'm1', name: 'Pat', type: 'Adult' }] }; S.profiles = { m1: { likes: ['Drama'] } }; draw()"); pg.wait_for_timeout(200)
        d = pg.evaluate(DOCK)
        check("with a household: family match %", "family match" in d["text"], d)
        pg.screenshot(path=str(SHOTS / "magic_score.png"))
        # a TV show (TVmaze): its viewers' rating, named
        r = pg.evaluate("(() => { S.sel = { key: 'tshow', title: 'Test Show', series: true, svc: 'Hulu', show: { id: 1, genres: ['Comedy'], rating: { average: 8.4 } } }; draw(); return 1; })()"); pg.wait_for_timeout(200)
        d = pg.evaluate(DOCK)
        check("a show: TVmaze viewers' rating, named", "8.4" in d["text"] and "TVmaze" in d["text"], d)
        # a game: no Magic Score
        pg.evaluate("S.sel = { key: 'g1', title: 'A at B', sport: true, isGame: true }; draw()"); pg.wait_for_timeout(200)
        d = pg.evaluate(DOCK)
        check("a game: no Magic Score", d["text"] == "", d)
        check("no page errors", not errs, errs[:2])
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
