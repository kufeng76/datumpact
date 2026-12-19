"""Run the English Studio trial with real HTTP, MCP and browser controls."""
from pathlib import Path
import re
import subprocess
import sys

from playwright.sync_api import expect, sync_playwright
from lifecycle import console, ROOT

shots = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def trial(page, home, url):
    errors, calls = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: calls.append(req.method) if req.method == "POST" else None)
    page.goto(url)
    page.set_default_timeout(4500)

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def verify(label):
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
        text = page.locator("body").evaluate("""body=>{
          const copy=body.cloneNode(true)
          copy.querySelectorAll('pre,code,textarea,script,[translate=no],[hidden]').forEach(el=>el.remove())
          const attrs = [...copy.querySelectorAll("*")].flatMap(el =>
            ["aria-label","title","placeholder"].map(a=>el.getAttribute(a)))
          return copy.textContent + attrs.join(" ")
        }""")
        assert not re.search("[一-龥]", text), (label, text)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), label
        if shots:
            page.screenshot(path=shots / f"studio-{label}.png", full_page=True)

    click("English")
    page.reload()
    page.get_by_label("Console key").fill((home / "console.key").read_text())
    click("Sign in")
    expect(page.locator("#metric")).to_have_text("2")
    page.get_by_label("Query scope").select_option("D06")
    click("Run query")
    expect(page.locator("#metric")).to_have_text("0")
    expect(page.locator(".evidence")).to_contain_text("Checks run · 6")
    verify("zero")
    # A broken success response must replace the last verified zero.
    for change in ({"data": {"overdue_count": False}}, {"data": {}}, {"version": None},
                   {"product": "different.product"}, {"data": {"overdue_count": -1}}):
        def malformed(route):
            response = route.fetch()
            route.fulfill(response=response, json=response.json() | change)
        page.route("**/console/query", malformed, times=1)
        click("Run query")
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
        assert not page.locator("#metric").count() and "OK" not in page.inner_text("#decision"), change
    click("Run query")
    expect(page.locator("#metric")).to_have_text("0")
    page.set_viewport_size({"width": 375, "height": 840})
    click("Missing manifest")
    click("Run query")
    expect(page.locator("#decision")).to_contain_text("NOT_READY")
    expect(page.locator("#metric")).to_have_count(0)
    verify("mobile")
    click("Integration")
    assert "Simulation is limited to Studio" in page.inner_text("main")
    assert "scenario" not in page.locator(".block pre").first.inner_text()
    click("中文")
    assert "故障模拟仅在 Studio 生效" in page.inner_text("main")
    click("English")
    click("Query")
    expect(page.locator("#decision")).to_contain_text("NOT_READY")
    click("Restore")
    expect(page.locator("#metric")).to_have_text("0")
    page.set_viewport_size({"width": 1280, "height": 850})
    for button in ("Contracts & lineage", "Integration", "Monitoring", "Team & access", "Reviews", "Studio"):
        click(button)
        verify(button.split()[0])
    click("Overdue projects")
    click("Integration")
    page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=url)
    page.get_by_role("button", name="Copy", exact=True).nth(1).click()
    expect(page.locator("#toast")).to_contain_text("Copied")
    copied = page.evaluate("navigator.clipboard.readText()")
    assert copied.splitlines() == [
        'export DPR_TOKEN="$(cat var/console/consumer.key)"',
        "PYTHONPATH=src .venv/bin/python -m dpr --home var/console mcp",
    ], "MCP clipboard must contain two shell commands"
    click("Studio")
    click("Create from SQL")
    click("Save draft")
    expect(page.locator("#saved")).to_contain_text("r1")
    click("Studio")
    expect(page.locator("#entries")).to_contain_text("No ID")
    page.get_by_label("Filter catalog").fill("Untitled")
    expect(page.locator(".entry")).to_have_count(1)
    before = calls.copy()
    click("中文")
    expect(page.locator(".entry")).to_contain_text("未命名草稿")
    click("English")
    assert calls == before
    click("Continue editing")
    expect(page.locator("#name")).to_have_value("")
    click("New product")
    click("Station traffic")
    verify("editor")
    sql = page.input_value("#sql")
    page.fill("#purpose", "运行监控")
    page.fill("#sql", sql.replace("COUNT(*)", "SUM(1)"))
    before = calls.copy()
    click("中文")
    click("English")
    assert calls == before and page.input_value("#purpose") == "运行监控"
    assert page.input_value("#sql") == sql.replace("COUNT(*)", "SUM(1)")
    click("Parse SQL")
    expect(page.locator("#preflight-error")).to_contain_text("SUM is unsupported")
    page.fill("#sql", sql)
    click("Parse SQL")
    verify("mapping")
    manifest = page.input_value("#manifest")
    page.fill("#manifest", "")
    click("Confirm mapping")
    verify("missing")
    click("Back")
    page.fill("#manifest", manifest)
    click("Confirm mapping")
    verify("confirm")
    page.fill("#expected", "3")
    page.check("#confirmed")
    click("Validate and run")
    expect(page.locator("#metric")).to_have_text("3")
    click("Show tests")
    verify("preview")
    click("Review release")
    verify("review")
    page.check("#reviewed")
    click("Publish locally")
    expect(page.locator("#metric")).to_have_text("3")
    expect(page.locator("main h1")).to_have_text("运行监控")
    subprocess.run([sys.executable, ROOT / "tools/tour/query.py", home, url.rsplit(":", 1)[1],
                    "--expect", "3"], check=True, timeout=30)
    click("Versions")
    verify("versions")
    click("Monitoring")
    expect(page.locator('#ops-product option[value="sandbox.volume"]')).to_contain_text("运行监控")
    page.locator('[data-product="sandbox.volume"]').click()
    click("Versions")
    click("New version")
    click("Parse SQL")
    click("Confirm mapping")
    page.fill("#expected", "3")
    page.check("#confirmed")
    click("Validate and run")
    click("Review release")
    verify("comparison")
    page.check("#reviewed")
    click("Publish locally")
    expect(page.locator("#product-version")).to_have_text("v1.0.1")
    click("Versions")
    click("Roll back")
    click("Confirm rollback")
    expect(page.locator("#product-version")).to_have_text("v1.0.0")
    assert not errors, errors
    print("PASS English Studio · language, evidence, mapping, review, clients and rollback")


with console() as (home, url), sync_playwright() as pw:
    browser = pw.chromium.launch()
    trial(browser.new_page(viewport=dict(width=1280, height=850)), home, url)
    browser.close()
