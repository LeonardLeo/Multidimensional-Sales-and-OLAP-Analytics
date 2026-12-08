"""Validate the generated report in Chromium at desktop and mobile widths."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path("results").resolve()


def run():
    images = ROOT / "screenshots"
    images.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for label, width, height in (("desktop", 1440, 1000), ("mobile", 390, 844)):
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto((ROOT / "report.html").as_uri())
            initial = page.locator("#kpis").inner_text()
            page.select_option("#year", "2024")
            page.select_option("#region", "North")
            filtered = page.locator("#kpis").inner_text()
            assert filtered != initial
            expected = page.evaluate("sum(data.leaf.filter(r=>r.month.startsWith('2024')&&r.region==='North')).lines")
            assert page.locator("#kpis .kpi").nth(2).locator("strong").inner_text() == f"{expected:,}"
            page.select_option("#metric", "units")
            assert page.locator("#view h2").first.inner_text().startswith("Units")
            page.select_option("#group", "channel")
            assert "channel" in page.locator("#view h2").first.inner_text()
            page.click("#reset")
            assert page.locator("#kpis").inner_text() == initial
            previous = page.locator("#page-info").inner_text()
            page.click("#next")
            assert page.locator("#page-info").inner_text() != previous
            page.click("#prev")
            assert page.locator("#page-info").inner_text() == previous
            for view in ("explore", "rollup", "rank", "sql"):
                page.click(f'button[data-view="{view}"]')
                assert page.locator(f'button[data-view="{view}"]').get_attribute("aria-pressed") == "true"
                assert page.locator("#view tbody tr").count() > 0
                if view == "rollup":
                    page.select_option("#level", "year")
                    assert page.locator("#view .panel").first.locator("tbody tr").count() == 2
                    page.select_option("#level", "quarter")
                    assert page.locator("#view .panel").first.locator("tbody tr").count() == 8
                if view == "rank":
                    page.select_option("#rankRegion", "North")
                    assert page.locator("#view .panel").first.locator("tbody tr").count() == 4
                    page.select_option("#band", "1")
                    assert page.locator("#view .panel").nth(1).locator("tbody tr").count() == 3
                    page.select_option("#rankRegion", "Midlands")
                    page.select_option("#band", "All")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (label,view)
                page.screenshot(path=str(images / f"{label}-{view}.jpg"), type="jpeg", quality=78, full_page=True)
            assert not errors, errors
            page.close()
        browser.close()


if __name__ == "__main__":
    run()
