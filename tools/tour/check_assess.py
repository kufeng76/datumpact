"""Exercise the decision aid with local-only inputs, including negative returns."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument("--url")
base = parser.parse_args().url or (Path(__file__).resolve().parents[2] / "docs/media/assess.html").as_uri()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for lang, width in (("en", 1400), ("zh", 390)):
        page = browser.new_page(viewport=dict(width=width, height=930))
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        response = page.goto(base + "?lang=" + lang)
        if response:
            assert response.ok
        assert page.locator("#shape").count() == 1
        requests = []
        page.on("request", lambda req: requests.append(req.url))
        def fit(level):
            expect(page.locator("#fit")).to_have_attribute("data-level", level)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        fit("trial")
        page.select_option("#manifest", "no")
        fit("prepare")
        page.select_option("#shape", "join")
        fit("unsupported")
        page.select_option("#shape", "count")
        page.select_option("#manifest", "yes")
        page.select_option("#source", "lab")
        fit("lab")
        page.select_option("#source", "sqlite")
        page.select_option("#scope", "fixed")
        fit("prepare")
        page.select_option("#scope", "bound")
        fit("trial")
        page.click("#reset")
        for selector, value in {"n": 4, "k": 6, "a0": 0, "b0": 20, "a1": 0, "b1": 2,
                                "a2": 0, "b2": 2, "a3": 2, "b3": 0.5, "a4": 0, "b4": 0}.items():
            page.fill("#" + selector, str(value))
        # 48h vs 28h + 24h. Extra 28h recovered at 24h/year.
        expect(page.locator("#saving")).to_contain_text("-4")
        expect(page.locator("#pay")).to_contain_text("14")
        page.fill("#k", "0")
        expect(page.locator("#pay")).to_have_attribute("data-mode", "never")
        page.fill("#n", "0")
        expect(page.locator("#bad")).to_be_visible()
        expect(page.locator("#totals")).to_be_hidden()
        page.click("#example")
        expect(page.locator("#totals")).to_be_visible()
        expect(page.locator("#totalA")).to_contain_text("80")
        expect(page.locator("#totalB")).to_contain_text("64")
        expect(page.locator("#saving")).to_contain_text("16")
        expect(page.locator("#pay")).to_contain_text("7.64")
        page.fill("#a3", "2")
        page.click("#lang")
        expect(page.locator("#saving")).to_contain_text("-8")
        expect(page.locator("#guide")).to_have_attribute("href", "https://github.com/kufeng76/datumpact/blob/main/docs/sql-migration" + (".zh-CN" if lang == "en" else "") + ".md")
        assert not requests and not errors, (requests, errors)
        print("PASS fit, costs, offline interaction", lang, width)
        page.close()
    browser.close()
