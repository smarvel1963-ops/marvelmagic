# test_lock.py
# Save to: C:\MarvelApps\marvelmagic\tests\test_lock.py
# The 30-day lock (js/membership.js, Scott 11/15: "All paid apps"). Serves the app on localhost, fakes the Hub relay (verify / code /
# confirm) and checks: a new device is open for 30 days; day 31 shows only the lock screen (price, Join link to Whop, QR, email box);
# the email + emailed code unlock it; a wrong email says so; the lock keeps the TV remote's arrows inside it; a member whose weekly
# check hasn't been reached for 3 weeks locks again. Nothing outside is called - the relay is faked.
# Run:  python tests\test_lock.py            (exit 0 = pass)    --shots saves tests\shots\lock_*.png
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_test import serve

FAILS = []
def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  {extra}"))
    if not ok: FAILS.append(name)

DAY = 86400000
GOOD = "household@example.com"
def fake_relay(state):
    def handler(route):
        req = json.loads(route.request.post_data or "{}"); state["calls"].append(req)
        t = req.get("task")
        if t == "verify":
            if req.get("app") != "marvelmagic": body = {"valid": False, "status": "wrong app"}
            elif req.get("buyer") in state.get("house", []): body = {"valid": True, "status": "household", "until": None} if state["confirmed"] else {"valid": False, "status": "needs code"}
            elif req.get("buyer") != GOOD: body = {"valid": False, "status": "not found"}
            elif not state["confirmed"]: body = {"valid": False, "status": "needs code"}
            else: body = {"valid": True, "status": "active", "until": None}
        elif t == "mmhouse":   # v11/28 households (relay v26): only the paid-up owner, on a device that proved the email
            if req.get("buyer") != GOOD or not state["confirmed"]: body = {"ok": False, "status": "needs code"}
            else:
                em = [e for e in (req.get("emails") or []) if e != "taken@example.com"]
                state["house"] = em; body = {"ok": True, "emails": em, "taken": [e for e in (req.get("emails") or []) if e == "taken@example.com"]}
        elif t == "code": body = {"sent": True}
        elif t == "confirm": state["confirmed"] = req.get("code") == "123456"; body = {"ok": state["confirmed"]}
        else: body = {"error": "unknown"}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
    return handler

def open_app(b, port, size, before=None, query=""):
    ctx = b.new_context(viewport={"width": size[0], "height": size[1]})
    state = {"calls": [], "confirmed": False}
    # Playwright runs the LAST matching route first: outside sites are blocked, then the relay fake is laid over them
    ctx.route(lambda u: not u.startswith(f"http://127.0.0.1:{port}") and "cdnjs.cloudflare.com" not in u, lambda r: r.abort())
    ctx.route("**/macros/s/**", fake_relay(state))
    if before: ctx.add_init_script(before)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/index.html{query}", wait_until="domcontentloaded"); pg.wait_for_timeout(1200)
    return ctx, pg, state, errs

def main():
    shots = "--shots" in sys.argv
    httpd, port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        print("\n[a new device]")
        ctx, pg, st, errs = open_app(b, port, (1672, 941))
        check("30 days left on a new device, not locked", pg.evaluate("mmMembership.daysLeft()") == 30 and not pg.evaluate("mmMembership.locked()") and not pg.query_selector("#mmLock"))
        check("no page errors", not errs, errs[:2]); ctx.close()

        print("\n[day 31]")
        old = f"localStorage.setItem('mm.trialStart', String(Date.now() - 31 * {DAY}));"
        ctx, pg, st, errs = open_app(b, port, (1672, 941), old)
        t = pg.inner_text("#mmLock") if pg.query_selector("#mmLock") else ""
        check("locked: one screen with the price", pg.evaluate("mmMembership.locked()") and "Your 30 free days are up" in t and "$4.99" in t and "a month" in t, t[:200])
        check("v11/18 Scott's style: 'Keep the magic playing.' over the theater, what stays together, one household price, Keep the Magic",
              "Keep the magic playing." in t and pg.evaluate("(document.querySelector('#mmLock .mml-heroimg') || {}).getAttribute('src')") == "hero_theater.jpg"
              and "ONE PRICE" in t and "Up to 6 people" in t and "Your TV guide" in t and "Keep the Magic - $4.99/month" in t, t[:400])
        check("a TV-wide screen: the pitch on the left, joining on the right", pg.evaluate("(() => { const l = document.querySelector('#mmLock .mml-l').getBoundingClientRect(), r = document.querySelector('#mmLock .mml-r').getBoundingClientRect(); return r.left >= l.right - 1; })()"))
        check("the Join button goes to the Whop checkout in a new tab", pg.evaluate("(() => { const a = document.querySelector('#mmLock .mml-join'); return a && a.href === 'https://whop.com/commander-marvel-por-picks/marvel-magic' && a.target === '_blank'; })()"))
        check("a QR code of the same link for the TV", pg.evaluate("!!document.querySelector('#mmlQr img, #mmlQr canvas')"))
        check("it covers the whole screen", pg.evaluate("(() => { const r = document.getElementById('mmLock').getBoundingClientRect(); return r.width >= innerWidth && r.height >= innerHeight; })()"))
        if shots: pg.screenshot(path=str(Path(__file__).parent / "shots" / "lock_tv.png"))
        pg.keyboard.press("ArrowDown"); pg.keyboard.press("ArrowDown")
        check("the remote's arrows stay inside the lock screen", pg.evaluate("document.getElementById('mmLock').contains(document.activeElement)"))
        pg.fill("#mmlEmailIn", "someone@else.com"); pg.click("#mmlEmail button"); pg.wait_for_timeout(300)
        check("a wrong email says so and stays locked", "couldn't find a Marvel Magic membership" in pg.inner_text("#mmLock") and pg.evaluate("mmMembership.locked()"))
        pg.fill("#mmlEmailIn", GOOD); pg.click("#mmlEmail button"); pg.wait_for_timeout(300)
        check("the right email: a code is emailed and asked for", "emailed a 6-digit code" in pg.inner_text("#mmLock") and any(c.get("task") == "code" for c in st["calls"]))
        check("every check names the app (marvelmagic)", all(c.get("app") == "marvelmagic" for c in st["calls"] if c.get("task") == "verify"))
        pg.fill("#mmlCodeIn", "999999"); pg.click("#mmlCode button"); pg.wait_for_timeout(300)
        check("a wrong code doesn't unlock", pg.evaluate("mmMembership.locked()"))
        pg.fill("#mmlCodeIn", "123456"); pg.click("#mmlCode button"); pg.wait_for_timeout(400)
        check("the right code unlocks: the lock screen is gone", not pg.evaluate("mmMembership.locked()") and not pg.query_selector("#mmLock"))
        pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(1000)
        check("still unlocked after opening again, no check needed", not pg.query_selector("#mmLock"))
        check("no page errors", not errs, errs[:2]); ctx.close()

        print("\n[a member who hasn't been checked for 3 weeks]")
        stale = old + f"localStorage.setItem('mm.member', JSON.stringify({{ buyer: 'x@y.com', ok: true, checked: Date.now() - 22 * {DAY} }}));"
        ctx, pg, st, errs = open_app(b, port, (390, 844), stale)
        check("locks again (weekly check + 2 weeks of grace both passed)", pg.evaluate("mmMembership.locked()") and pg.query_selector("#mmLock") is not None)
        check("on a phone the QR is hidden (tap Join instead)", pg.evaluate("getComputedStyle(document.querySelector('#mmLock .mml-qrbox')).display") == "none" and pg.evaluate("document.getElementById('mmlQr').offsetParent") is None)
        if shots: pg.screenshot(path=str(Path(__file__).parent / "shots" / "lock_phone.png"))
        ctx.close()
        fresh = old + f"localStorage.setItem('mm.member', JSON.stringify({{ buyer: '{GOOD}', ok: true, checked: Date.now() - 2 * {DAY} }}));"
        ctx, pg, st, errs = open_app(b, port, (390, 844), fresh)
        check("a member checked 2 days ago is open with no call", not pg.query_selector("#mmLock") and not st["calls"])
        ctx.close()

        print("\n[v11/21 the last 7 free days, back from Whop, Settings]")
        d25 = f"localStorage.setItem('mm.trialStart', String(Date.now() - 25 * {DAY}));"
        ctx, pg, st, errs = open_app(b, port, (390, 844), f"localStorage.setItem('mm.trialStart', String(Date.now() - 5 * {DAY}));")
        check("day 5: no free-days notice", not pg.query_selector("#mmTrialNote")); ctx.close()
        ctx, pg, st, errs = open_app(b, port, (390, 844), d25)
        t = pg.inner_text("#mmTrialNote") if pg.query_selector("#mmTrialNote") else ""
        check("day 25: a notice says 5 free days left, with Keep the Magic to Whop", "5 free days left" in t and pg.evaluate("document.querySelector('#mmTrialNote a').href") == "https://whop.com/commander-marvel-por-picks/marvel-magic", t)
        check("the notice sits above the phone's bottom menu", pg.evaluate("(() => { const n = document.getElementById('mmTrialNote').getBoundingClientRect(), m = document.querySelector('nav').getBoundingClientRect(); return n.bottom <= m.top + 1; })()"))
        if shots: pg.screenshot(path=str(Path(__file__).parent / "shots" / "lock_note_phone.png"))
        pg.click("#mmTrialNote button"); pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(900)
        check("closed: it stays away for the rest of the day", not pg.query_selector("#mmTrialNote"))
        check("no page errors", not errs, errs[:2]); ctx.close()

        ctx, pg, st, errs = open_app(b, port, (1672, 941), d25, "?welcome=1")
        t = pg.inner_text("#mmLock") if pg.query_selector("#mmLock") else ""
        check("back from Whop (?welcome=1): Welcome screen asks for the joined email", "Welcome to Marvel Magic!" in t and "Enter the email you joined with" in t and pg.evaluate("document.activeElement && document.activeElement.id") == "mmlEmailIn", t[:200])
        check("the welcome flag is taken out of the address bar", "welcome" not in pg.url)
        pg.click("[data-mmlclose]"); pg.wait_for_timeout(200)
        check("Not now closes it (still in the free days)", not pg.query_selector("#mmLock") and not pg.evaluate("mmMembership.locked()"))
        pg.evaluate("showTab(10)"); pg.wait_for_timeout(300)
        check("Settings shows the free days left", "5 free days left." in pg.inner_text("#view"))
        pg.click("[data-mmunlock]"); pg.wait_for_timeout(200)
        pg.fill("#mmlEmailIn", GOOD); pg.click("#mmlEmail button"); pg.wait_for_timeout(300)
        pg.fill("#mmlCodeIn", "123456"); pg.click("#mmlCode button"); pg.wait_for_timeout(500)
        v = pg.inner_text("#view")
        check("Settings 'Already joined? Unlock' -> email + code unlocks; Settings then says Member", not pg.query_selector("#mmLock") and "Member." in v and GOOD in v and not pg.query_selector("#mmTrialNote"), v[:300])
        check("no page errors", not errs, errs[:2]); ctx.close()

        print("\n[the owner never locks (Scott 11/21)]")
        OWNER = "smarvel1963@gmail.com"
        ctx, pg, st, errs = open_app(b, port, (1672, 941), old)
        pg.fill("#mmlEmailIn", OWNER); pg.click("#mmlEmail button"); pg.wait_for_timeout(300)
        check("typing the owner email alone does NOT unlock (a code is emailed first)", pg.evaluate("mmMembership.locked()") and "emailed a 6-digit code" in pg.inner_text("#mmLock"))
        pg.fill("#mmlCodeIn", "123456"); pg.click("#mmlCode button"); pg.wait_for_timeout(500)
        check("the owner's code unlocks for good, with no Whop membership", not pg.evaluate("mmMembership.locked()") and pg.evaluate("mmMembership.owner()") and not pg.query_selector("#mmLock"))
        pg.evaluate("showTab(10)"); pg.wait_for_timeout(300)
        check("Settings says Owner - never locks", "Owner." in pg.inner_text("#view"))
        ctx.close()
        ctx, pg, st, errs = open_app(b, port, (390, 844), f"localStorage.setItem('mm.trialStart', String(Date.now() - 400 * {DAY})); localStorage.setItem('mm.owner', JSON.stringify({{ ok: true, at: Date.now() - 300 * {DAY} }})); localStorage.setItem('mm.member', JSON.stringify({{ buyer: 'x@y.com', ok: false, checked: Date.now() - 200 * {DAY} }}));")
        check("an owner device a year on, failed membership check: still open, no calls", not pg.query_selector("#mmLock") and not st["calls"])
        ctx.close()
        ctx, pg, st, errs = open_app(b, port, (1672, 941), old)
        pg.evaluate(f"mmMembership.signedIn({{ email: '{OWNER}', emailVerified: false, isAnonymous: false }})"); pg.wait_for_timeout(200)
        check("an unverified Google email doesn't unlock", pg.evaluate("mmMembership.locked()"))
        pg.evaluate("mmMembership.signedIn({ email: 'someone@else.com', emailVerified: true, isAnonymous: false })"); pg.wait_for_timeout(200)
        check("someone else's Google sign-in doesn't unlock", pg.evaluate("mmMembership.locked()"))
        pg.evaluate(f"mmMembership.signedIn({{ email: '{OWNER.upper()}', emailVerified: true, isAnonymous: false }})"); pg.wait_for_timeout(300)
        check("the owner's Google sign-in unlocks this device", not pg.evaluate("mmMembership.locked()") and not pg.query_selector("#mmLock"))
        check("no page errors", not errs, errs[:2]); ctx.close()

        print("\n[v11/28 households (Scott 11/28 'yes build it')]")
        KID = "member@example.com"
        ctx, pg, st, errs = open_app(b, port, (1672, 941), old)
        check("a device not unlocked with the owner's email can't share", pg.evaluate("mmMembership.syncHouse(['member@example.com'])") == "unlock"
              and pg.evaluate("mmMembership.houseState(['member@example.com'])") == "unlock" and not any(c.get("task") == "mmhouse" for c in st["calls"]))
        pg.fill("#mmlEmailIn", GOOD); pg.click("#mmlEmail button"); pg.wait_for_timeout(300)
        pg.fill("#mmlCodeIn", "123456"); pg.click("#mmlCode button"); pg.wait_for_timeout(500)
        r = pg.evaluate(f"mmMembership.syncHouse(['{KID.upper()}', 'not an email', '{KID}'])")
        call = next((c for c in st["calls"] if c.get("task") == "mmhouse"), {})
        check("the owner shares: the relay gets the household emails (cleaned, one each) with the owner's email + device",
              r == "ok" and call.get("emails") == [KID] and call.get("buyer") == GOOD and call.get("app") == "marvelmagic" and call.get("device"), call)
        check("the household box then says everyone is shared", pg.evaluate(f"mmMembership.houseState(['{KID}'])") == "shared")
        pg.evaluate(f"mmMembership.syncHouse(['{KID}', 'taken@example.com'])")
        check("relay v26: an email already in another home comes back as taken and is named", pg.evaluate("mmMembership.houseTaken()") == ["taken@example.com"])
        check("a changed list is not 'shared' until it's sent again", pg.evaluate(f"mmMembership.houseState(['{KID}', 'two@example.com'])") != "shared")
        ctx.close()
        st2 = {"calls": [], "confirmed": False, "house": [KID]}
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.route(lambda u: not u.startswith(f"http://127.0.0.1:{port}") and "cdnjs.cloudflare.com" not in u, lambda r: r.abort())
        ctx.route("**/macros/s/**", fake_relay(st2)); ctx.add_init_script(old)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(1200)
        check("the lock screen tells household members to use their own email", "in a household? Enter your email" in pg.inner_text("#mmLock"))
        pg.fill("#mmlEmailIn", KID); pg.click("#mmlEmail button"); pg.wait_for_timeout(300)
        check("a household member's email still needs its own 6-digit code", pg.evaluate("mmMembership.locked()") and "emailed a 6-digit code" in pg.inner_text("#mmLock"))
        pg.fill("#mmlCodeIn", "123456"); pg.click("#mmlCode button"); pg.wait_for_timeout(500)
        check("then the member's phone unlocks on the owner's membership", not pg.evaluate("mmMembership.locked()") and not pg.query_selector("#mmLock"))
        check("no page errors", not errs, errs[:2]); ctx.close()
        b.close()
    httpd.shutdown()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
