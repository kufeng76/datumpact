"""Browser acceptance against the exported site, including keyboard and URL state."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

url = sys.argv[1].rstrip("/") + "/playground.html"
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for lang in ("en", "zh"):
        for width in (375, 1280):
            page = browser.new_page(viewport=dict(width=width, height=890))
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url + "?lang=" + lang)
            page.set_default_timeout(2500)
            for key, status in (("D06", "OK"), ("missing", "NOT_READY"), ("restore", "OK"),
                                ("D03", "CHECK_FAILED"), ("D04", "NOT_READY"), ("D01", "OK")):
                button = page.locator(f'[data-key="{key}"]')
                button.focus()
                page.keyboard.press("Enter")
                assert button.evaluate("b=>b===document.activeElement && b.matches(':focus-visible')")
                assert page.inner_text("#status") == status
                assert ('"data"' in page.inner_text("#response")) == (status == "OK")
                assert ('overdue_count' in page.inner_text("#report")) == (status == "OK")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                if shots:
                    page.screenshot(path=shots / f"{lang}-{width}-{key}.png", full_page=True)
            page.goto("about:blank")
            page.goto(url + "?lang=" + lang + "#missing")
            assert page.inner_text("#status") == "NOT_READY" and not page.inner_text("#agent").count("0")
            page.click("#language")
            assert page.url.endswith("#missing") and page.inner_text("#status") == "NOT_READY"
            assert page.locator("html").get_attribute("lang").startswith("zh" if lang == "en" else "en")
            page.click("#reset")
            assert page.inner_text("#status") == "OK" and page.url.endswith("#D06")
            # Simulate mismatched assets after a partial update.
            page.evaluate("recording.cases.missing.response.data={overdue_count:99}")
            page.click('[data-key="missing"]')
            assert page.inner_text("#status") == "UNAVAILABLE"
            for selector in ("#response", "#agent", "#report", "#raw"):
                assert not page.inner_text(selector), selector
            assert not errors, errors
            page.close()
            print("PASS replay", lang, width)
    browser.close()
