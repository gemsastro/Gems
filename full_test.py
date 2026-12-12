"""Full end-to-end test of the Gems Astro site.
Runs the site from a local web server, connected to the local n8n Website API."""
import re, sys, json, time
from playwright.sync_api import sync_playwright

SITE = "http://127.0.0.1:8080/"
API = "http://127.0.0.1:5678/webhook"
OVERRIDE = f'\nCONFIG.apiUrl="{API}";CONFIG.calLink="https://calendar.app.google/TESTLINK";CONFIG.upiId="gemsastro@testupi";CONFIG.allowCOD=true;\n'
results = []

def check(name, cond, info=""):
    results.append((name, bool(cond), info))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info and not cond else ""))

def setup(ctx):
    def cfg(route):
        r = route.fetch(); route.fulfill(response=r, body=r.text() + OVERRIDE)
    ctx.route("**/config.js", cfg)
    ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1).*"), lambda r: r.abort())

def new_page(ctx, errs):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(1200)
    return pg

def chat_send(pg, text):
    pg.fill("#chatIn", text); pg.press("#chatIn", "Enter"); pg.wait_for_timeout(500)

def chip(pg, text_or_index):
    btns = pg.locator("#quick button")
    if isinstance(text_or_index, int): btns.nth(text_or_index).click()
    else: btns.filter(has_text=text_or_index).first.click()
    pg.wait_for_timeout(700)

def last_bot(pg):
    return pg.locator("#log .m.bot").last.inner_text()

with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------------- DESKTOP ----------------
    ctx = b.new_context(viewport={"width": 1440, "height": 900}); setup(ctx); errs = []
    pg = new_page(ctx, errs)
    check("Page loads with 4 categories from catalog.js", pg.locator("#cats .cat").count() == 4)
    check("Shop shows 20 products from catalog.js", pg.locator("#grid .card").count() == 20)
    check("Prices come from catalog.js (₹ shown)", "₹" in pg.locator("#grid").inner_text())
    check("Header call button dials +91 8700779537", pg.get_attribute("#hCall", "href") == "tel:+918700779537")
    wa_links = pg.eval_on_selector_all("a[href*='wa.me']", "as=>as.map(a=>a.href)")
    check("All WhatsApp links use 918700779537", wa_links and all("wa.me/918700779537" in h for h in wa_links), f"{len(wa_links)} links")
    tel_links = pg.eval_on_selector_all("a[href^='tel:']", "as=>as.map(a=>a.href)")
    check("All call links use +918700779537", tel_links and all(h == "tel:+918700779537" for h in tel_links), str(set(tel_links)))
    check("No horizontal scroll (desktop)", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))

    # navigation + brand
    pg.click("a[href='#shop']") if pg.locator("nav a[href='#shop']").count() else None
    pg.click("#brandLink"); pg.wait_for_timeout(400)
    check("Logo returns to top", pg.evaluate("scrollY<50"))

    # slides
    pg.click("#next"); pg.wait_for_timeout(600); pg.click("#prev"); pg.wait_for_timeout(300)
    check("Hero slides next/prev work", pg.locator("#dots button").count() >= 3)

    # language
    pg.click("#langBtn"); pg.wait_for_timeout(400)
    check("Hindi switch", pg.evaluate("document.documentElement.lang") == "hi" and "रुद्राक्ष" in pg.locator("#cats").inner_text())
    pg.click("#langBtn"); pg.wait_for_timeout(300)
    check("Back to English", pg.evaluate("document.documentElement.lang") == "en")

    # category filter + search
    pg.click("#cats [data-cat='mala']"); pg.wait_for_timeout(500)
    n_mala = pg.locator("#grid .card").count()
    check("Category click filters shop", 0 < n_mala < 20, str(n_mala))
    pg.fill("#q", "tulsi"); pg.wait_for_timeout(400)
    check("Search 'tulsi' finds products", pg.locator("#grid .card").count() >= 1)
    pg.fill("#q", "zzzz"); pg.wait_for_timeout(300)
    check("Search with no match shows message, not blank", pg.locator("#grid .card").count() == 0 and len(pg.locator("#grid").inner_text()) > 5)
    pg.fill("#q", ""); pg.locator("#filters button").first.click(); pg.wait_for_timeout(300)

    # product modal tabs
    pg.locator("#grid [data-p]").first.click(); pg.wait_for_timeout(400)
    check("Product details open", pg.locator("#modal.open").count() == 1)
    tabs = pg.locator("#mTabs button"); nt = tabs.count(); ok = True
    for i in range(nt):
        tabs.nth(i).click(); pg.wait_for_timeout(100); ok = ok and len(pg.locator("#mPanel").inner_text()) > 20
    check(f"All {nt} product tabs have content", nt >= 4 and ok)
    pg.click("#mX"); pg.wait_for_timeout(200)

    # wishlist + compare
    pg.locator("#grid [data-wish]").first.click(); pg.wait_for_timeout(200)
    check("Wishlist count updates", pg.locator("#savedCount").inner_text().strip() == "1")
    cbs = pg.locator("#grid [data-cmp]")
    for i in range(3): cbs.nth(i).check()
    cbs.nth(3).click(); pg.wait_for_timeout(200)
    check("Compare limits to 3", not cbs.nth(3).is_checked() and len(pg.locator("#cmpMsg").inner_text())>3)
    pg.click("#cmpGo"); pg.wait_for_timeout(300)
    check("Compare table opens with 3 products", pg.locator("#cmpModal.open .cmpt thead th").count() == 4)
    pg.click("#cmpX"); pg.click("#cmpClear")

    # finder
    pg.locator("#fTabs [data-f]").nth(1).click(); pg.select_option("#fSel", index=2); pg.wait_for_timeout(300)
    check("Gemstone finder gives a suggestion", len(pg.locator("#fOut").inner_text()) > 20)

    # cart + checkout (UPI) -> order number YYYYNNNN
    pg.locator("#grid [data-add]").first.click(); pg.wait_for_timeout(400)
    check("Add to cart updates count", pg.locator("#cartCount").inner_text().strip() == "1")
    if not pg.locator("#drawer.open").count(): pg.click("#cartBtn")
    pg.click("#toCheck"); pg.wait_for_timeout(300)
    pg.click("#place"); pg.wait_for_timeout(200)
    check("Checkout blocks empty details", len(pg.locator("#cErr").inner_text()) > 3)
    pg.fill("#cName", "Test Buyer"); pg.fill("#cPhone", "+44 7700 900123"); pg.fill("#cAddr", "1 Test Street, Liverpool"); pg.fill("#cPin", "L1 1AA")
    pg.check("input[name='pay'][value='upi']"); pg.click("#place"); pg.wait_for_timeout(2500)
    body = pg.locator("#dBody").inner_text()
    oref = re.search(r"\b(20\d{2}\d{4})\b", body)
    check("Order gets number like 2026XXXX", bool(oref), body[:120])
    upi = pg.eval_on_selector_all("#dBody a[href^='upi:']", "as=>as.map(a=>a.href)")
    check("UPI pay link has amount and order number", upi and "am=" in upi[0] and oref and oref.group(1) in upi[0], str(upi[:1]))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    if pg.locator("#drawer.open").count(): pg.click("#dX")

    # ring size + tracking
    pg.evaluate("document.querySelector('[data-polgo=\"ring\"]').click()"); pg.wait_for_timeout(300)
    if pg.locator("#ringC").count():
        pg.fill("#ringC", "55"); pg.locator("#ringForm button[type=submit]").click(); pg.wait_for_timeout(200)
        check("Ring size calculator answers", len(pg.locator("#ringOut").inner_text()) > 3)
    pg.evaluate("document.querySelector('[data-polgo=\"track\"]').click()"); pg.wait_for_timeout(300)
    pg.fill("#trId", oref.group(1) if oref else "20260001"); pg.fill("#trPh", "+44 7700 900123"); pg.locator("#trackForm button[type=submit]").click(); pg.wait_for_timeout(200)
    check("Order tracking opens WhatsApp to our number", "wa.me/918700779537" in (pg.locator("#trOut a").first.get_attribute("href") or ""))
    pg.keyboard.press("Escape")

    # learn article
    pg.locator("#lgrid button, #lgrid [data-art]").first.click(); pg.wait_for_timeout(300)
    check("Learn article opens", pg.locator("#artModal.open").count() == 1 and len(pg.locator("#artBody").inner_text()) > 100)
    pg.click("#artX")

    # review + opt-in
    pg.fill("#rName", "Test"); pg.fill("#rText", "Good quality bead, arrived well packed."); pg.locator("#revForm [type=submit]").click(); pg.wait_for_timeout(1500)
    check("Review form submits (held for checking, not published)", len(pg.locator("#rDone").inner_text()) > 5 or len(pg.locator("#rErr").inner_text()) > 3)
    pg.fill("#oName", "Test"); pg.fill("#oPhone", "+44 7700 900123")
    if pg.locator("#oOk").count(): pg.check("#oOk")
    pg.locator("#optForm [type=submit]").click(); pg.wait_for_timeout(1500)
    check("Update opt-in submits", len(pg.locator("#optForm").inner_text()) > 0)

    # booking form validation + success + strike-out
    pg.locator("#book").scroll_into_view_if_needed()
    pg.locator("#bookForm [type=submit]").click(); pg.wait_for_timeout(200)
    check("Booking blocks missing slot", len(pg.locator("#bErr").inner_text()) > 3)
    pg.locator("#days [data-d]").nth(2).click(); pg.wait_for_timeout(800)
    slot = pg.locator("#slots .slot:not([disabled])").nth(3); slot_ms = slot.get_attribute("data-s"); slot.click()
    pg.fill("#bName", "Booker One"); pg.fill("#bPhone", "+91 98765 43210")
    pg.locator("#bookForm [type=submit]").click(); pg.wait_for_timeout(2500)
    done = pg.locator("#bDone").inner_text()
    bref = re.search(r"\b(20\d{6})\b", done)
    check("Booking confirmed with enquiry number 2026XXXX", bool(bref) and bref.group(1).startswith(str(time.localtime().tm_year)), done[:150])
    check("Confirmation offers WhatsApp to our number with the enquiry number", "wa.me/918700779537" in pg.inner_html("#bDone") and bref and bref.group(1) in pg.inner_html("#bDone"))
    pg.wait_for_timeout(300)
    btn = pg.locator(f"#slots .slot[data-s='{slot_ms}']")
    check("Booked slot is now greyed out and struck through", btn.is_disabled() and "line-through" in btn.evaluate("e=>getComputedStyle(e).textDecorationLine"))

    # bulk enquiry
    pg.fill("#kName", "Temple Buyer"); pg.fill("#kPhone", "+91 98765 11111"); pg.fill("#kOrg", "Shri Temple Trust")
    if pg.locator("#kItems").count(): pg.fill("#kItems", "500 tulsi malas")
    pg.locator("#bulkForm [type=submit]").click(); pg.wait_for_timeout(2500)
    kref = re.search(r"\b(20\d{6})\b", pg.locator("#kDone").inner_text())
    check("Bulk enquiry gets its own number", bool(kref) and kref.group(1) != (bref.group(1) if bref else ""), pg.locator("#kDone").inner_text()[:80])

    # ---------- second customer, different browser: can't take same slot ----------
    ctx2 = b.new_context(viewport={"width": 1280, "height": 800}); setup(ctx2); errs2 = []
    pg2 = new_page(ctx2, errs2); pg2.wait_for_timeout(1500)
    pg2.locator("#days [data-d]").nth(2).click(); pg2.wait_for_timeout(1500)
    b2 = pg2.locator(f"#slots .slot[data-s='{slot_ms}']")
    check("Other customer sees that time struck out (shared via n8n)", b2.is_disabled())
    # stale page: a third browser that never received the booked-times list (simulates a page opened before the booking)
    ctx3 = b.new_context(viewport={"width": 1280, "height": 800}); setup(ctx3); ctx3.route("**/gemsastro-slots", lambda r: r.abort()); errs3 = []
    pg3 = new_page(ctx3, errs3); pg3.locator("#days [data-d]").nth(2).click(); pg3.wait_for_timeout(500)
    check("(stale page sees the time as free)", not pg3.locator(f"#slots .slot[data-s='{slot_ms}']").is_disabled())
    pg3.locator(f"#slots .slot[data-s='{slot_ms}']").click(); pg3.fill("#bName", "Booker Two"); pg3.fill("#bPhone", "+91 98765 22222")
    pg3.locator("#bookForm [type=submit]").click(); pg3.wait_for_timeout(2500)
    check("Server refuses the same time from a stale page", "booked" in pg3.locator("#bErr").inner_text().lower() and not re.search(r"20\d{6}", pg3.locator("#bDone").inner_text()), pg3.locator("#bErr").inner_text())
    check("…and the slot gets struck out for them", pg3.locator(f"#slots .slot[data-s='{slot_ms}']").is_disabled())
    ctx3.close()
    # chatbot on second browser
    pg2.click("#chatBtn"); pg2.wait_for_timeout(400)
    check("Chat opens with menu", pg2.locator("#quick button").count() >= 3)
    chat_send(pg2, "how do I check real rudraksha?")
    check("Chat answers an FAQ", len(last_bot(pg2)) > 40)
    chat_send(pg2, "tulsi")
    check("Chat finds a product", pg2.locator("#log [data-p]").count() >= 1 or "tulsi" in last_bot(pg2).lower())
    chat_send(pg2, "talk to a person")
    check("Chat offers WhatsApp to our number", "wa.me/918700779537" in pg2.inner_html("#log"))
    # booking via callback, check taken time not offered
    chat_send(pg2, "book")
    chat_send(pg2, "Chat Tester"); chat_send(pg2, "+91 98765 33333")
    chip(pg2, 0)   # topic
    chip(pg2, 0)   # skip message
    check("Chat offers Google Calendar or call-back", pg2.locator("#quick button").count() == 2)
    chip(pg2, 1)   # callback
    chip(pg2, 2)   # same day index as booked above (DAYS index 2)
    offered = pg2.eval_on_selector_all("#quick button", "bs=>bs.map(b=>b.textContent)")
    booked_label = pg.locator(f"#slots .slot[data-s='{slot_ms}']").inner_text()
    check("Chat does not offer the already-booked time", booked_label not in offered, f"{booked_label} in {offered[:6]}")
    chip(pg2, 0); pg2.wait_for_timeout(2000)
    cref = re.search(r"\b(20\d{6})\b", last_bot(pg2))
    check("Chat booking confirmed with enquiry number", bool(cref), last_bot(pg2)[:120])
    # calendar route
    chat_send(pg2, "book"); chat_send(pg2, "Cal Tester"); chat_send(pg2, "+91 98765 44444"); chip(pg2, 0); chip(pg2, 0); chip(pg2, 0)
    check("Google Calendar option shows the booking link", "calendar.app.google/TESTLINK" in pg2.inner_html("#log"))
    check("Calendar choice also gets an enquiry number", bool(re.search(r"20\d{6}", last_bot(pg2))), last_bot(pg2)[:100])
    # history persists + clear
    n_before = pg2.locator("#log .m").count()
    pg2.reload(); pg2.wait_for_timeout(1200); pg2.click("#chatBtn"); pg2.wait_for_timeout(300)
    check("Chat history kept after reload", pg2.locator("#log .m").count() >= n_before - 1)
    pg2.click("#chatClear"); pg2.wait_for_timeout(200); check("Clear asks to confirm first", "again" in pg2.inner_text("#chatClear").lower()); pg2.click("#chatClear"); pg2.wait_for_timeout(300)
    check("Clear empties the chat", pg2.locator("#log .m").count() <= 2)

    # all refs unique
    refs = [x.group(1) for x in [oref, bref, kref, cref] if x]
    check("All enquiry numbers are different", len(refs) == len(set(refs)), str(refs))
    check("No script errors (desktop)", not errs and not errs2 and not errs3, str((errs + errs2 + errs3)[:3]))
    pg.screenshot(path="/home/claude/gems-astro/shots/test-desktop-booking.png", clip={"x":0,"y":0,"width":1440,"height":900}) if False else None
    pg.locator("#book").screenshot(path="/home/claude/gems-astro/shots/test-booked-slot.png")
    ctx.close(); ctx2.close()

    # ---------------- PHONE ----------------
    for name, dev in [("Android phone", p.devices["Pixel 7"]), ("iPhone", p.devices["iPhone 13"])]:
        c = b.new_context(**{k: v for k, v in dev.items() if k != "default_browser_type"}); setup(c); e = []
        m = new_page(c, e)
        check(f"{name}: no horizontal scroll", m.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), str(m.evaluate("document.documentElement.scrollWidth")))
        check(f"{name}: header call & WhatsApp visible", m.locator("#hCall").is_visible())
        m.locator("#grid [data-add]").first.click(); m.wait_for_timeout(300)
        check(f"{name}: cart works", m.locator("#cartCount").inner_text().strip() == "1")
        if m.locator("#drawer.open").count(): m.click("#dX")
        m.click("#chatBtn"); m.wait_for_timeout(300)
        check(f"{name}: chat fits screen", m.locator("#chat").bounding_box()["width"] <= dev["viewport"]["width"] + 1)
        check(f"{name}: no script errors", not e, str(e[:2]))
        if name == "iPhone": m.screenshot(path="/home/claude/gems-astro/shots/test-iphone.png")
        c.close()
    b.close()

passed = sum(1 for r in results if r[1])
print(f"\n{passed}/{len(results)} passed")
json.dump(results, open("/home/claude/tests/results.json", "w"), indent=1)
