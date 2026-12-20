"""Exercise the shipped console in Chromium against a new isolated loopback host."""
import argparse
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def exercise(page, url, home, start, shots):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: errors.append("external request") if not
            request.url.startswith((url + "/", "blob:" + url)) else None)
    page.goto(url)
    page.get_by_label("控制台密钥").fill((home / "console.key").read_text())

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def capture(name):
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=shots / (name + ".png"), full_page=True)

    def metric(value):
        expect(page.locator("#metric")).to_have_text(value)

    click("进入控制台")
    metric("2")
    print(f"First verified query after launch: {monotonic() - start:.2f}s")
    capture("workbench")
    for case, status in [("模拟迟到", "NOT_READY"), ("清单缺失", "NOT_READY"), ("对账不符", "CHECK_FAILED")]:
        click(case)
        click("运行查询")
        expect(page.locator("#decision")).to_contain_text(status)
        expect(page.locator("#metric")).to_have_count(0)
    capture("blocked")
    click("恢复正常")
    metric("2")
    # Change scope before the previous response reaches the workspace.
    def change_scope(route):
        response = route.fetch()
        page.get_by_label("查询范围").select_option("D06")
        route.fulfill(response=response)

    page.route("**/console/query", change_scope, times=1)
    click("运行查询")
    expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
    expect(page.locator("#metric")).to_have_count(0)
    click("运行查询")
    metric("0")
    page.get_by_placeholder("搜索数据产品").fill("收费")
    page.locator("[data-product='traffic.station_daily_volume']").click()
    metric("3")
    click("契约与血缘")
    expect(page.locator("main")).to_contain_text("vehicle_pass")
    capture("lineage")
    click("接入示例")
    page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=url)
    page.get_by_role("button", name="复制", exact=True).nth(1).click()
    expect(page.locator("#toast")).to_contain_text("已复制")
    copied = page.evaluate("navigator.clipboard.readText()")
    import shlex
    # This server uses --workspace. Both snippets must target that exact host.
    rest, mcp = page.locator(".block pre").all_text_contents()[1:3]
    assert mcp == copied
    auth, launch = copied.splitlines()
    assert auth == rest.splitlines()[0]
    prefix = 'export DPR_TOKEN="$(cat '
    assert auth.startswith(prefix) and auth.endswith(')"')
    assert shlex.split(auth[len(prefix):-2]) == [str(home / "consumer.key")]
    assert shlex.split(launch) == ["PYTHONPATH=src", ".venv/bin/python", "-m", "dpr", "--home", str(home), "mcp"]
    assert (home / "consumer.key").read_text().strip() not in copied
    expect(page.locator("main")).to_contain_text("query_product")
    expect(page.locator("main")).to_contain_text("/v1/products/traffic.station_daily_volume/query")
    page.get_by_placeholder("搜索数据产品").fill("")
    click("新建数据产品")
    click("收费站通行量")
    capture("wizard")
    def upload(field, path):
        page.locator(f'input[data-file="{field}"]').set_input_files(path)
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
        expect(page.locator("#" + field)).to_have_value(path.read_text())

    station = ROOT / "examples/wizard/station"
    upload("sql", ROOT / "examples/station-volume/query.sql")
    upload("ddl", station / "schema.sql")
    start_sql = monotonic()
    page.get_by_label("产品标识").fill("sandbox.browser")
    click("解析 SQL")
    expect(page.locator("main")).to_contain_text("station_id")
    upload("csv", station / "rows.csv")
    expect(page.locator("#manifest")).to_have_value("")
    click("确认字段映射")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#decision")).to_contain_text("NOT_READY")
    expect(page.get_by_role("button", name="审核发布")).to_have_count(0)
    click("上一步")
    click("上一步")
    manifest = (station / "manifest.csv").read_text()
    page.locator("#manifest").fill(manifest.replace("S001,PUBLISHED,3", "S001,PUBLISHED,9"))
    click("确认字段映射")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#decision")).to_contain_text("CHECK_FAILED")
    expect(page.locator("main")).to_contain_text("试跑未通过 · 不可发布")
    expect(page.locator("main")).to_contain_text("过滤前的全部样本行数")
    expect(page.get_by_role("button", name="审核发布")).to_have_count(0)
    click("上一步")
    click("上一步")
    upload("manifest", station / "manifest.csv")
    click("确认字段映射")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    metric("3")
    print(f"SQL to verified draft: {monotonic() - start_sql:.2f}s")
    capture("preview")
    with page.expect_download() as download:
        click("导出草案")
    zip_path = home / "export.zip"
    download.value.save_as(zip_path)
    with ZipFile(zip_path) as archive:
        assert len(archive.namelist()) == 5 and b"status: draft" in archive.read("product.odps.yaml")
    subprocess.run([sys.executable, "-m", "dpr", "validate", zip_path], check=True,
                   cwd=ROOT, env=dict(os.environ, PYTHONPATH=str(ROOT / "src")))

    def publish():
        click("审核发布")
        expect(page.locator("dialog")).to_contain_text("当前样本通过")
        page.get_by_label("已审核当前版本").check()
        click("确认发布")
        expect(page.locator("main h1")).to_contain_text("收费站通行车次")

    publish()
    expect(page.locator("#product-version")).to_have_text("v1.0.0")
    metric("3")
    click("版本管理")
    previous_tab = page.context.new_page()
    previous_tab.goto(url)
    previous_tab.get_by_label("控制台密钥").fill((home / "console.key").read_text())
    previous_tab.get_by_role("button", name="进入控制台").click()
    expect(previous_tab.locator("#metric")).to_have_text("2")
    previous_tab.locator("[data-product='sandbox.browser']").click()
    expect(previous_tab.locator("#metric")).to_have_text("3")
    click("创建新版本")
    page.get_by_label("产品版本").fill("1.1.0")
    sql = page.get_by_label("查询 SQL")
    sql.fill(sql.input_value().strip() + " AND event_id != 'E001'")
    click("解析 SQL")
    click("确认字段映射")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    metric("2")

    # Navigate before the automatic post-publish query returns. The tab must
    # switch immediately and remain selected when that response arrives.
    during_refresh = []

    def hold_refresh(route):
        response = route.fetch()
        click("版本管理")
        during_refresh.append(page.get_by_role("button", name="回滚版本", exact=True).is_visible())
        route.fulfill(response=response)

    page.route("**/console/query", hold_refresh, times=1)
    publish()
    expect(page.locator("#product-version")).to_have_text("v1.1.0")
    expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
    assert during_refresh == [True], "tab change was lost while the query was in flight"
    expect(page.get_by_role("button", name="回滚版本", exact=True)).to_be_visible()
    capture("versions")
    previous_tab.get_by_role("button", name="运行查询").click()
    expect(previous_tab.locator("#toast")).to_contain_text("版本已变化")
    expect(previous_tab.locator("#metric")).to_have_count(0)
    previous_tab.get_by_role("button", name="刷新并重查").click()
    expect(previous_tab.locator("#metric")).to_have_text("2")
    previous_tab.close()
    click("回滚版本")
    click("确认回滚")
    expect(page.locator("#product-version")).to_have_text("v1.0.0")
    click("查询工作台")
    metric("3")
    response = page.request.post(url + "/v1/products/sandbox.browser/query",
                                 headers={"Authorization": "Bearer " + (home / "consumer.key").read_text()},
                                 data={"pass_date": "2026-12-16", "station_id": "S001"})
    assert response.ok and response.json()["data"] == {"vehicle_count": 3}
    page.set_viewport_size({"width": 390, "height": 844})
    click("运行查询")
    metric("3")
    capture("mobile")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    print("PASS M3 Chromium · scenarios, authoring, ZIP, review, activation, rollback, mobile")

    page.set_viewport_size({"width": 1380, "height": 950})
    click("新建数据产品")
    click("订单统计示例")
    expect(page.locator("#name")).to_have_value("orders.valid_count")
    click("从已有 SQL 开始")
    expect(page.locator("#sql")).to_have_value("")
    orders = ROOT / "examples/wizard/orders"
    sql = (orders / "v1.sql").read_text()
    page.locator("#sql").fill(sql.replace("status =", "UPPER(status) ="))
    upload("ddl", orders / "schema.sql")
    click("解析 SQL")
    expect(page.locator("#preflight-error")).to_contain_text("UPPER")
    expect(page.locator("#csv")).to_have_count(0)
    capture("preflight-error")
    page.locator("#sql").fill(sql)
    click("解析 SQL")
    expect(page.locator("#preflight")).to_contain_text("预检通过")
    page.locator("#csv").fill((orders / "rows.csv").read_text().replace("S001", "BR021"))
    page.locator("#manifest").fill((orders / "manifest.csv").read_text().replace("S001", "BR021"))
    page.locator("#original").fill("BR021")
    click("映射到沙箱")
    expect(page.locator("#csv")).to_have_value((orders / "rows.csv").read_text())
    expect(page.locator("#name")).to_have_value("sandbox.order_count")
    page.locator("#name").fill("orders.order_count")
    capture("map")
    click("确认字段映射")
    expect(page.locator("#state-hint")).to_contain_text("PUBLISHED")
    page.locator("#ready").fill("PUBLISHED")
    page.locator("#unique").fill("order_id")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    metric("3")
    click("审核发布")
    page.get_by_label("已审核当前版本").check()
    click("确认发布")
    expect(page.locator("main h1")).to_contain_text("order_count")
    metric("3")
    click("接入示例")
    page.get_by_role("button", name="复制验证命令").click()
    expect(page.locator("#toast")).to_contain_text("已复制")
    command = page.evaluate("navigator.clipboard.readText()")
    import shlex
    args = shlex.split(command)
    assert args[:2] == [".venv/bin/python", "tools/tour/query.py"]
    assert "orders.order_count" in args and "order_count" in args and "1.0.0" in args
    assert (home / "consumer.key").read_text().strip() not in command
    client = subprocess.run([sys.executable, *args[1:]], cwd=ROOT, capture_output=True, text=True, timeout=35)
    assert client.returncode == 0 and "order_count = 3" in client.stdout, client.stderr
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    print("PASS SQL preflight, custom scope mapping, generated query command")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screens", type=Path)
    parser.add_argument("--with-model", action="store_true", help="Exercise the configured local Ollama model")
    args = parser.parse_args()
    if args.with_model and not os.environ.get("DPR_OLLAMA_MODEL"):
        parser.error("--with-model requires DPR_OLLAMA_MODEL")
    with TemporaryDirectory() as work:
        home = Path(work).resolve() / "trial's console"
        start = monotonic()
        cmd = [sys.executable, "-m", "dpr", "console", "--workspace", str(home), "--port", "0", "--no-open"]
        with subprocess.Popen(cmd, env=dict(os.environ, PYTHONPATH=str(ROOT / "src")), cwd=ROOT,
                              stdout=subprocess.PIPE, text=True) as server:
            try:
                with selectors.DefaultSelector() as sel:
                    sel.register(server.stdout, selectors.EVENT_READ)
                    if not sel.select(15):
                        raise TimeoutError("console startup")
                line = server.stdout.readline()
                if not line:
                    raise RuntimeError("console did not start")
                url = json.loads(line)["url"]
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch()
                    context = browser.new_context(viewport={"width": 1440, "height": 960}, locale="zh-CN")
                    page = context.new_page()
                    page.set_default_timeout(6000)
                    exercise(page, url, home, start, args.screens)
                    from browser_studio import exercise_model, exercise_studio, exercise_intake
                    exercise_intake(context, url, home)
                    exercise_studio(context.new_page(), url, home, args.screens)
                    from browser_review import exercise_review
                    exercise_review(context.new_page(), url, home, args.screens)
                    from browser_monitor import exercise_monitor
                    exercise_monitor(context.new_page(), url, home, args.screens)
                    from browser_team import exercise_team
                    exercise_team(browser, url, home, args.screens)
                    if args.with_model:
                        exercise_model(context.new_page(), url, home, args.screens)
                    browser.close()
            finally:
                server.terminate()


if __name__ == "__main__":
    main()
