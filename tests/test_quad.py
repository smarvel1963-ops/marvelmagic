# test_quad.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_quad.py
# Magic 4-Screen (Scott 12/13): opens from Free TV, each box is picked (live channel, pasted link), sound follows the tapped box, the picks
# are kept, and the YouTube players really load (not "Video unavailable"). Run:  python tests\test_quad.py  (exit 0 = pass, --shots = picture)
import sys
from playwright.sync_api import sync_playwright
from smoke_test import serve, ROOT

fails = []
def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else "  " + str(extra)[:300]))
    if not ok: fails.append(name)

httpd, port = serve()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"]); pg = b.new_page(viewport={"width": 1672, "height": 941})
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)) if "isExternalMethodAvailable" not in str(e) else None)   # that one is inside YouTube's own player
    pg.goto(f"http://127.0.0.1:{port}/index.html"); pg.wait_for_timeout(2500)
    pg.evaluate("localStorage.removeItem('mm_quad'); Q.boxes = [null, null, null, null]; showTab(4)"); pg.wait_for_timeout(800)
    check("Free TV has the 4-Screen button", pg.locator("[data-quad]").count() >= 1)
    pg.locator("[data-quad]").first.click(); pg.wait_for_timeout(300)
    check("4-Screen opens with 4 empty boxes", pg.locator("#quad .qbox").count() == 4 and pg.locator("#quad .qempty").count() == 4)
    pg.locator("[data-qpick='0']").click(); pg.wait_for_timeout(300)
    check("picker lists the live channels", pg.locator("#back [data-qlive]").count() == 11 and "ABC News Live" in pg.inner_text("#back"))
    pg.locator("#back [data-qlive]", has_text="ABC News Live").click(); pg.wait_for_timeout(300)
    check("box 1 plays ABC News Live, sound on box 1", "live_stream?channel=UCBi2mrWuNuyYy4gbM6fU18Q" in (pg.get_attribute("#qf0", "src") or "") and pg.locator("#quad .qbox.snd").count() == 1)
    pg.locator("[data-qpick='1']").click(); pg.wait_for_timeout(300)
    pg.fill("#qlq", "not a link"); pg.locator("#qlf button").click(); pg.wait_for_timeout(200)
    check("a bad link is refused, picker stays open", pg.evaluate("document.getElementById('back').open"))
    pg.fill("#qlq", "https://www.youtube.com/watch?v=jNQXAC9IVRw"); pg.locator("#qlf button").click(); pg.wait_for_timeout(300)
    check("box 2 plays the pasted YouTube video", "/embed/jNQXAC9IVRw" in (pg.get_attribute("#qf1", "src") or ""))
    pg.locator("[data-qsnd='0']").click(); pg.wait_for_timeout(200)
    check("tapping box 1's sound moves the sound there", pg.evaluate("Q.sound") == 0 and "snd" in (pg.get_attribute("[data-qbox='0']", "class") or ""))
    check("picks are kept on this device", pg.evaluate("JSON.parse(localStorage.getItem('mm_quad')).filter(Boolean).length") == 2)
    pg.wait_for_timeout(6000)
    for i in (0, 1):
        fr = pg.frame_locator(f"#qf{i}"); txt = ""
        try: txt = fr.locator("body").inner_text(timeout=5000)
        except Exception as e: txt = "ERR " + str(e)[:80]
        check(f"box {i + 1} YouTube player loads (no 'unavailable' / error)", "unavailable" not in txt.lower() and "error" not in txt.lower()[:200] and not txt.startswith("ERR"), txt[:160])
    pg.locator("[data-qpick='2']").click(); pg.wait_for_timeout(300); pg.fill("#qlq", "https://youtu.be/dQw4w9WgXcQ"); pg.locator("#qlf button").click(); pg.wait_for_timeout(8000)
    check("a video its owner keeps on YouTube shows a plain note + Pick something else", pg.locator("[data-qbox='2'] .qerr").count() == 1, pg.inner_text("[data-qbox='2']")[:120])
    if "--shots" in sys.argv: pg.screenshot(path=str(ROOT / "tests" / "shots" / "quad.png"))
    pg.locator("[data-qclose]").click(); pg.wait_for_timeout(200)
    check("Close returns to the app", pg.evaluate("document.getElementById('quad').hidden") and not errs, errs)
    b.close()
httpd.shutdown()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
