# test_magic_match.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_magic_match.py
# Magic Match (Scott 12/05: "yes build magic match"): Home's button -> who's watching + mood + time -> 3 movies with Magic Match %,
# Family Match % when more than one person watches, and the reasons. Guards: only your services or free; fits the time; never a movie
# you've watched; a kid watching = family movies only; "3 more" never repeats; works from the remote (arrows + Enter); Back closes it.
# Run:  python tests\test_magic_match.py     (exit 0 = pass)    Screenshots: tests\shots\magic_match_*.png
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
        "localStorage.setItem('mm_likes', JSON.stringify(['Comedy','Action'])); localStorage.setItem('mm_history', JSON.stringify([{k:'x',title:'Barbie',at:1}]));")
SHOTS = Path(__file__).resolve().parent / "shots"
RULES = """(() => { const r = S.mm.picks; if (!r || !r.picks) return { n: -1 };
  return { n: r.picks.length, bad_svc: r.picks.filter(c => !hasIt(c.x.svc)).map(c => c.x.title + ' / ' + c.x.svc),
    too_long: r.picks.filter(c => S.mm.time && c.x.mins > S.mm.time).map(c => c.x.title + ' ' + c.x.mins),
    watched: r.picks.filter(c => c.x.title === 'Barbie').length, keys: r.picks.map(c => c.x.key),
    mood: r.picks.filter(c => S.mm.mood !== 'Any mood' && !(c.x.genres || []).some(g => (MOOD2G[S.mm.mood] || []).includes(g))).map(c => c.x.title),
    notkid: r.picks.filter(c => !c.x.kid).length, fam: r.picks.map(c => c.fam), why: document.querySelectorAll('.mmwhy li').length,
    pct: [...document.querySelectorAll('.mmpct')].map(e => e.textContent) }; })()"""

def main():
    SHOTS.mkdir(exist_ok=True)
    httpd, port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for size in [(1672, 941), (390, 844)]:
            ctx = b.new_context(viewport={"width": size[0], "height": size[1]}); ctx.add_init_script(SEED)
            pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1500)
            pg.evaluate("showTab(HOME)"); pg.wait_for_timeout(500)
            tag = "tv" if size[0] > 1000 else "phone"
            check(f"{tag}: Home shows the Magic Match button", pg.evaluate("!!document.querySelector('[data-mmopen]')"))
            pg.evaluate("document.querySelector('[data-mmopen]').click()"); pg.wait_for_timeout(300)
            check(f"{tag}: it opens with Find focused", pg.evaluate("mmOpen() && document.activeElement && document.activeElement.hasAttribute('data-mmfind')"))
            # remote: Up into the choices, Enter picks one
            if tag == "tv":
                pg.evaluate("document.querySelector('[data-mmmood=\"Funny\"]').focus()"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
                check("tv: Enter on a mood picks it and keeps the highlight there", pg.evaluate("S.mm.mood === 'Funny' && document.activeElement.dataset.mmmood === 'Funny'"))
                pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(150)
                check("tv: Down from the moods reaches the time choices", pg.evaluate("document.activeElement && document.activeElement.hasAttribute('data-mmtime')"), pg.evaluate("document.activeElement && document.activeElement.outerHTML.slice(0,80)"))
            else:
                pg.evaluate("document.querySelector('[data-mmmood=\"Funny\"]').click()")
            pg.evaluate("document.querySelector('[data-mmtime=\"130\"]').click()"); pg.wait_for_timeout(200)
            pg.evaluate("document.querySelector('[data-mmfind]').click()")
            pg.wait_for_function("S.mm.picks && S.mm.picks !== 'wait'", timeout=30000); pg.wait_for_timeout(300)
            r = pg.evaluate(RULES)
            check(f"{tag}: 3 picks", r["n"] == 3, r)
            check(f"{tag}: only your services or free", not r["bad_svc"], r["bad_svc"])
            check(f"{tag}: fits the time", not r["too_long"], r["too_long"])
            check(f"{tag}: fits the mood", not r["mood"], r["mood"])
            check(f"{tag}: never a movie you've watched", r["watched"] == 0)
            check(f"{tag}: each pick has a % and reasons", len(r["pct"]) == 3 and r["why"] >= 9, (r["pct"], r["why"]))
            check(f"{tag}: Watch is focused on the first pick", pg.evaluate("document.activeElement && document.activeElement.dataset.mmwatch === '0'"))
            pg.screenshot(path=str(SHOTS / f"magic_match_{tag}.png"), full_page=False)
            first = r["keys"]
            pg.evaluate("document.querySelector('[data-mmmore]').click()"); pg.wait_for_timeout(300)
            r2 = pg.evaluate(RULES)
            check(f"{tag}: 3 more never repeats", r2["n"] == 3 and not set(first) & set(r2["keys"]), (first, r2["keys"]))
            # Watch opens the pick's own service
            pg.evaluate("window._o = []; window.openWin = (u, s) => window._o.push([u, s]); ['Netflix','Hulu','Prime Video','Peacock'].forEach(markReady)")
            pg.evaluate("document.querySelector('[data-mmwatch=\"0\"]').click()"); pg.wait_for_timeout(6000)
            o = pg.evaluate("[window._o[0], S.mm.picks.picks[0].x.svc]")
            check(f"{tag}: Watch opens the pick on its service", bool(o[0]) and o[0][1] == o[1], o)
            # Back closes it
            pg.evaluate("S.mm.open = true; draw()"); pg.evaluate("goBack()"); pg.wait_for_timeout(200)
            check(f"{tag}: Back closes Magic Match (Home again)", pg.evaluate("!mmOpen() && !!document.querySelector('[data-mmopen]')"))
            check(f"{tag}: no page errors", not errs, errs[:2])
            ctx.close()
        # two people + a kid: Family Match and family movies only
        ctx = b.new_context(viewport={"width": 1672, "height": 941}); ctx.add_init_script(SEED)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1500)
        pg.evaluate("""S.house = { members: [{ id: 'm1', name: 'Pat', type: 'Adult' }, { id: 'k1', name: 'Sam', type: 'Kid' }] };
            S.profiles = { m1: { likes: ['Drama', 'Romance'] }, k1: { likes: ['Animation'] } }; showTab(HOME);
            document.querySelector('[data-mmopen]').click(); document.querySelector('[data-mmwho="m1"]').click(); document.querySelector('[data-mmfind]').click();""")
        pg.wait_for_function("S.mm.picks && S.mm.picks !== 'wait'", timeout=30000); pg.wait_for_timeout(300)
        r = pg.evaluate(RULES)
        check("two people: a Family Match % with each person's %", r["n"] == 3 and all(f is not None for f in r["fam"]) and pg.evaluate("document.querySelectorAll('.mmeach span').length") == 6, r)
        pg.evaluate("document.querySelector('[data-mmwho=\"k1\"]').click(); document.querySelector('[data-mmfind]').click()"); pg.wait_for_timeout(300)
        r = pg.evaluate(RULES)
        check("a kid watching: family movies only", r["n"] > 0 and r["notkid"] == 0, r)
        pg.screenshot(path=str(SHOTS / "magic_match_family.png"))
        check("family: no page errors", not errs, errs[:2])
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
