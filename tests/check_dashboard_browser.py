#!/usr/bin/env python3
"""Private dashboard browser checks (1440px/390px, keyboard, error state).

Run: python3 tests/check_dashboard_browser.py URL [SCREENSHOT_DIR]
Uses the already-installed Playwright and /usr/bin/chromium. Credentials come
from FG_TEST_USER / FG_TEST_PASSWORD (defaults are local-test placeholders).
"""
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (" :: " + str(detail) if detail else ""))
    if not ok:
        FAILS.append(name)


def wait_text(page, selector, needle, timeout=8000):
    deadline = time.monotonic() + timeout / 1000
    while time.monotonic() < deadline:
        if needle in page.locator(selector).inner_text():
            return True
        page.wait_for_timeout(100)
    return False


def main(args):
    if not 1 <= len(args) <= 2:
        print(__doc__)
        return 2
    base = args[0].rstrip("/")
    shots = Path(args[1]) if len(args) == 2 else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    user = os.environ.get("FG_TEST_USER", "owner")
    password = os.environ.get("FG_TEST_PASSWORD", "testpass")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
        ctx = browser.new_context(viewport={"width": 1440, "height": 900},
                                  http_credentials={"username": user, "password": password})
        page = ctx.new_page()
        errors, foreign = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("request", lambda r: foreign.append(r.url) if not r.url.startswith(base) else None)
        response = page.goto(base + "/dashboard", wait_until="load")
        check("dashboard 200", response.status == 200, response.status)
        check("stats rendered", wait_text(page, "#total-cli", "1"))
        check("90 daily rows", page.locator("#trend-body tr").count() == 90)
        check("no stale notice after success", not page.locator("#stale").is_visible())

        for width in (1440, 390):
            page.set_viewport_size({"width": width, "height": 900})
            page.evaluate("scrollTo(0,0)")
            check("no page overflow %d" % width,
                  page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
                  page.evaluate("document.documentElement.scrollWidth"))
            scroll = page.locator(".table-scroll").first
            box = scroll.bounding_box()
            check("daily table height bounded %d" % width, bool(box) and box["height"] <= 289, box)
            check("daily table actually scrolls %d" % width,
                  scroll.evaluate("e => e.scrollHeight > e.clientHeight"))
            check("sticky table header %d" % width,
                  page.locator("th").first.evaluate("e => getComputedStyle(e).position") == "sticky")
            cells = page.evaluate("""() => [...document.querySelectorAll('#trend-body tr:first-child td')]
                .map(e => { const r = e.getBoundingClientRect();
                  return {w: r.width, right: r.right, text: e.textContent}; })""")
            check("all daily columns readable %d" % width,
                  len(cells) == 3 and all(c["w"] > 8 and c["right"] <= width + 1 for c in cells), cells)
            route_cells = page.evaluate("""() => [...document.querySelectorAll('#routes-body tr:first-child td')]
                .map(e => { const r = e.getBoundingClientRect();
                  return {w: r.width, right: r.right, text: e.textContent}; })""")
            check("route columns readable %d" % width,
                  bool(route_cells) and all(c["w"] > 8 and c["right"] <= width + 1 for c in route_cells),
                  route_cells)
            scroll.evaluate("e => e.scrollTop = 0")
            scroll.focus()
            for _ in range(6):
                page.keyboard.press("ArrowDown")
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline and scroll.evaluate("e => e.scrollTop") == 0:
                page.wait_for_timeout(100)
            check("keyboard scrolls daily table %d" % width,
                  scroll.evaluate("e => e.scrollTop > 0"),
                  scroll.evaluate("e => e.scrollTop"))
            if shots:
                page.evaluate("scrollTo(0,0)")
                page.screenshot(path=str(shots / ("dashboard-%d.png" % width)), full_page=True)

        page.set_viewport_size({"width": 1440, "height": 900})
        slow = [False]

        def slow_settings(route):
            slow[0] = True
            time.sleep(0.4)
            route.continue_()

        page.route("**/api/admin/settings", slow_settings)
        page.locator("#toggle").click()
        check("export link inactive while busy", slow[0] and not page.locator("#export").get_attribute("href"))
        check("toggle disabled while busy", page.locator("#toggle").is_disabled())
        page.unroute("**/api/admin/settings", slow_settings)
        check("pause applied", wait_text(page, "#collection-state", "Paused"))
        check("export restored after busy", page.locator("#export").get_attribute("href") == "/api/admin/export")
        page.locator("#toggle").click()
        check("resume applied", wait_text(page, "#collection-state", "Enabled"))

        # Retry failure must not leave a live-looking control over stale data.
        def fail_stats(route):
            route.fulfill(status=503, content_type="application/json", body='{"error":"unavailable"}')

        page.route("**/api/admin/stats", fail_stats)
        page.evaluate("document.getElementById('retry').click()")
        check("failed refresh surfaced", wait_text(page, "#error-text", "HTTP 503"))
        check("retained stats marked stale", "stale" in page.locator("#generated").inner_text())
        check("toggle disabled after failed refresh", page.locator("#toggle").is_disabled())
        check("stale notice visible after failed refresh", page.locator("#stale").is_visible())
        check("data-stale set after failed refresh",
              page.locator("main").get_attribute("data-stale") == "true",
              page.locator("main").get_attribute("data-stale"))
        page.evaluate("location.reload()")
        page.wait_for_load_state("load")
        check("failure banner shown", wait_text(page, "#error-text", "HTTP 503"))
        check("toggle stays disabled on failure", page.locator("#toggle").is_disabled())
        check("toggle label honest on failure", "Unavailable" in page.locator("#toggle").inner_text())
        check("export inactive on failure", not page.locator("#export").get_attribute("href"))
        check("first-load failure has no prior render",
              page.locator("#generated").inner_text() == "—",
              page.locator("#generated").inner_text())
        check("stale notice hidden on first-load failure", not page.locator("#stale").is_visible())
        check("no data-stale on first-load failure",
              page.locator("main").get_attribute("data-stale") is None,
              page.locator("main").get_attribute("data-stale"))
        check("no private data in failure UI", "cli_completed" not in page.locator("main").inner_text())
        if shots:
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(path=str(shots / "dashboard-error-390.png"), full_page=False)
        check("same-origin requests only", not foreign, foreign[:3])
        real_errors = [e for e in errors if "503 (Service Unavailable)" not in e]
        check("no console or page errors", not real_errors, real_errors[:3])
        ctx.close()
        browser.close()
    print("\nfailures: %d" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
