"""Exercise the self-contained dashboard offline at desktop and mobile sizes."""
import csv
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def slider(page, field, value):
    page.locator("#"+field).evaluate("""(el, val) => {
        el.value = val;
        el.dispatchEvent(new Event("input", {bubbles:true}));
    }""", value)


def verify(page, width):
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda req: requests.append(req.url))
    page.route("**/*", lambda route: route.abort())
    page.set_content((ROOT/"dashboard.html").read_text(encoding="utf-8"))
    winner = page.locator("#winner")
    check(winner.inner_text() == "Study Cloudflare first", "Default peer")
    check("$215.365m" in page.locator("#audit").inner_text(), "Operating cash bridge")
    check("39.23%" in page.locator("#rationale").inner_text(), "Growth display")
    check(page.locator(".pair").count() == 3, "Company count")
    with (ROOT/"outputs/scenarios.csv").open(encoding="utf-8") as stream:
        scenarios = list(csv.DictReader(stream))
    mismatches = page.evaluate("""cases => cases.filter(c => {
        const rows = dataset.rows.filter(r => r.q === +c.q && r.basis === c.basis);
        const result = decide(rows,+c.gross_floor_pct,+c.cash_floor_pct,c.profitable === 'True',c.priority);
        const name = result.leaders.map(r=>r.company).sort().join(' + ') || 'Hold';
        return name !== c.first_review || result.eligible.length !== +c.eligible;
    })""", scenarios)
    check(len(scenarios) == 432 and not mismatches, f"Dashboard and SQL diverged {mismatches[:2]}")
    slider(page, "gross", 75)
    check("Datadog" in winner.inner_text(), "High margin")
    slider(page, "gross", 50)
    check("DigitalOcean" in winner.inner_text(), "Lower margin")
    slider(page, "gross", 65)
    slider(page, "cash", 30)
    check("Hold" in winner.inner_text(), "Empty state")
    page.locator("#reset").click()
    page.locator("#profitable").check()
    check("Datadog" in winner.inner_text(), "Operating income filter")
    page.locator("#reset").click()
    page.locator("#priority").select_option("gross")
    check("Datadog" in winner.inner_text(), "Alternative ranking")
    page.locator("#reset").click()
    page.locator("#quarter").select_option("2")
    check("Datadog" in winner.inner_text(), "Quarter change")
    page.locator("#basis").select_option("ytd")
    check("Cloudflare" in winner.inner_text(), "Cumulative view")
    page.locator("#tabs button").last.click()
    page.locator("#source summary").click()
    links = page.locator("#source a")
    check(links.count() == 2 and "1582961/" in links.first.get_attribute("href"), "Filing references")
    check(page.evaluate("document.documentElement.scrollWidth") <= width, "Horizontal overflow")
    with page.expect_download() as event:
        page.locator("#export").click()
    with event.value.path().open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == 3 and all(r["q"] == "2" and r["basis"] == "ytd" for r in rows), "Export context")
    check([r["company"] for r in rows if r["first_review"] == "true"] == ["Cloudflare"], "Export winner")
    check(not errors and not requests, f"Script errors or remote loads {errors} {requests}")
    print(f"{width}px passed. 432 decisions, inputs, reset, sources and CSV verified without network requests.")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM_PATH") or None)
        for width in (1440, 390):
            tab = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            verify(tab, width)
            tab.close()
        browser.close()
