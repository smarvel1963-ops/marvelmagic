# test_guide_hop.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_guide_hop.py
# Guide hop (Scott 12/05, Fire TV remote: "on the guide list the top panels hop and looks weird bouncing back and forth as you try to go
# down"). The preview panel above the guide was as tall as its show's text, so every redraw while listings arrived (each one redraws the
# guide, for a long time on a Fire Stick) moved the guide under the highlight, and the next Down glided the page back. Guards:
#   1. on TV/PC the preview is ONE height for every show, and its buttons are never cut off;
#   2. Down presses with redraws landing in between: the guide stays put on screen (no back and forth);
#   3. after a redraw the highlight is the same box (row + spot), not the box at the same button count.
# Run:  python tests\test_guide_hop.py     (exit 0 = pass)
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_test import serve

FAILS = []
def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  {extra}"))
    if not ok: FAILS.append(name)

SVC = "['YouTube TV','Sling Orange','Peacock','Netflix']"
SEED = f"localStorage.setItem('mm_mine', JSON.stringify({SVC})); localStorage.setItem('mm_setup', JSON.stringify({SVC})); localStorage.setItem('mm_tipster', JSON.stringify({{on:false}}));"

def main():
    httpd, port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for size in [(960, 540), (1672, 941)]:
            ctx = b.new_context(viewport={"width": size[0], "height": size[1]}); ctx.add_init_script(SEED)
            pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1500)
            pg.evaluate("showTab(0)"); pg.wait_for_function("document.querySelectorAll('#ggrid > .row').length > 10", timeout=30000); pg.wait_for_timeout(2500)
            # 1. every show the preview can hold: same height, buttons inside
            r = pg.evaluate("""(() => { const seen = new Set(), out = [];
                for (const x of items.filter(i => i && i.net && i.title).slice(0, 400)) { if (seen.has(x.title)) continue; seen.add(x.title); if (out.length >= 25) break;
                  S.sel = x; draw(); const g = document.querySelector('.gpv'), bt = document.querySelector('.gpvb'); if (!g || !bt) continue;
                  const gr = g.getBoundingClientRect(), br = bt.getBoundingClientRect(); out.push([Math.round(gr.height), Math.round(gr.bottom - br.bottom)]); }
                S.sel = null; draw(); return out; })()""")
            hs = sorted(set(h for h, _ in r))
            check(f"{size[0]}: the preview is one height for every show ({len(r)} shows)", len(r) >= 3 and len(hs) == 1, hs)
            check(f"{size[0]}: its buttons are never cut off", all(gap >= 0 for _, gap in r), [x for x in r if x[1] < 0][:3])
            # 2. Down presses with redraws in between (what listings arriving do)
            pg.evaluate("window.scrollTo(0,0); document.querySelector('#ggrid .track .cell').focus()"); pg.wait_for_timeout(300)
            pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(900)
            pg.evaluate("window._log=[]; window._t=setInterval(()=>{ window._log.push(Math.round(document.getElementById('ggrid').getBoundingClientRect().top)); }, 30);")
            sels = pg.evaluate("items.filter(i => i && i.net && i.title).slice(0, 60).map((_, k) => k)")
            for k in range(12):
                pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(120)
                pg.evaluate(f"(() => {{ const xs = items.filter(i => i && i.net && i.title); S.sel = xs[{k * 5} % xs.length]; const y = window.scrollY; draw(); window.scrollTo(0, y); }})()")
                pg.wait_for_timeout(250)
            pg.wait_for_timeout(800)
            tops = pg.evaluate("clearInterval(window._t), window._log")
            check(f"{size[0]}: the guide stays put while you go down and it redraws", max(tops) - min(tops) <= 2, sorted(set(tops))[:8])
            # 3. same box after a redraw
            same = pg.evaluate("""(() => { const a = document.activeElement; const ri = [...document.querySelectorAll('#ggrid > .row')].indexOf(a.closest('.row')), l = a.style.left;
                const xs = items.filter(i => i && i.net && i.title); S.sel = xs[7]; draw(); const b = document.activeElement;
                return [ri, l, [...document.querySelectorAll('#ggrid > .row')].indexOf(b.closest && b.closest('.row')), b.style && b.style.left]; })()""")
            check(f"{size[0]}: after a redraw the highlight is the same box", same[0] == same[2] and same[1] == same[3], same)
            check(f"{size[0]}: no page errors", not errs, errs[:2])
            ctx.close()
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
