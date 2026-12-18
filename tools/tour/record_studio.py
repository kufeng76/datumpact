"""Record the synthetic receipt handoff. Only render verified local responses."""
import argparse
from html import escape
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from lifecycle import Demo, ROOT, console

WORK = ROOT / "var/tour/studio"
SAMPLE = ROOT / "examples/wizard/receipts"
NAME = "stock.receipts"


def run(page, demo, home, quick, shots):
    started = monotonic()
    timeline = []
    results = []
    roles = {role: demo.admin("member-save", name=name, role=role)["key"]
             for name, role in [("dev.lin", "developer"), ("review.chen", "reviewer"), ("ops.li", "operator")]}

    def cue(second, chapter, en, zh, photo=None):
        print(second, en, flush=True)
        timeline.append([round(monotonic() - started, 3), chapter, en, zh])
        if photo and shots:
            shots.mkdir(exist_ok=True, parents=True)
            page.screenshot(path=shots / (photo + ".png"), full_page=photo != "studio-repair")
        page.wait_for_timeout(60 if quick else max(100, int((second + started - monotonic()) * 1000)))

    def idle():
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
        page.wait_for_timeout(100)

    def login(role):
        # Same recording surface, distinct server-issued identities, never film keys.
        if page.url == "about:blank":
            page.goto(demo.url)
        page.evaluate("k=>sessionStorage.setItem('dpr-key',k)", roles[role])
        page.reload()
        expect(page.locator("#account")).to_contain_text(
            dict(developer="dev.lin", reviewer="review.chen", operator="ops.li", consumer="reader.wu")[role])
        idle()

    def click(*labels):
        for label in labels:
            page.get_by_role("button", name=label, exact=True).click()
            idle()

    def fill(field, value):
        page.locator("#"+field).fill(value)

    def evidence():
        fill("csv", (SAMPLE/"rows.csv").read_text())
        fill("manifest", (SAMPLE/"manifest.csv").read_text())
        click("确认字段映射")

    def trial():
        page.get_by_label("口径与依据已确认").check()
        click("验证并试跑")

    def submit():
        click("提交审核", "确认提审")
        login("reviewer")
        click("审核候选")

    def approve():
        page.get_by_label("已审核当前版本").check()
        click("确认发布")

    def verify(version, expected):
        login("consumer")
        expect(page.locator("#metric")).to_have_text(str(expected))
        expect(page.locator("#product-version")).to_have_text("v"+version)
        args = [sys.executable, "tools/tour/query.py", "--product", NAME, "--version", version,
                "--params", '{"biz_day":"2026-12-16","site":"S001"}', "--field", "receipt_count",
                "--expect", str(expected), "--", str(home), str(urlsplit(demo.url).port)]
        output = subprocess.check_output(args, text=True, cwd=ROOT, timeout=35)
        assert f"PASS REST + MCP {version} receipt_count = {expected}" in output
        results.append((version, expected, output))

    login("developer")
    cue(4, 1, "Start in Studio. How many receipts passed inspection?", "开发者进入 Studio。两张入库单，几张已通过？", "studio-start")
    click("从 SQL 创建")
    fill("name", NAME)
    fill("purpose", "按仓库和日期统计已通过的入库单")
    fill("ddl", (SAMPLE/"schema.sql").read_text())
    fill("sql", (SAMPLE/"all.sql").read_text())
    cue(9, 1, "The existing SQL counts every row. It omits the status filter.", "已有 SQL 漏掉了状态条件，会把待处理的单据算进去。")
    click("解析 SQL")
    evidence()
    trial()
    expect(page.locator("#metric")).to_have_text("2")
    cue(15, 1, "Nine checks pass, yet two is wrong. The business rule is still unchecked.", "契约测试 9 项通过，结果 2 却有误。业务口径还未核验。", "studio-unchecked")
    click("上一步")
    fill("expected", "1")
    cue(20, 1, "The independent reference says one approved receipt. Both rows must arrive.", "两条都应到。业务方独立核定的通过数是 1。")
    trial()
    expect(page.locator("#diagnosis")).to_contain_text("与业务预期不一致")
    cue(25, 2, "The mismatch now blocks release. Inspect the predicate.", "独立预期拦下错误结果。请检查过滤条件。", "studio-blocked")
    click("辅助修正 SQL")
    fill("request", "按 received_on 和 warehouse 统计 phase 为 OK 的记录数")
    click("生成建议")
    expect(page.locator("dialog")).to_contain_text("保留原接口")
    cue(32, 2, "Review the offline suggestion. Keep the original request and result names.", "离线规则补回过滤条件，保留参数名和输出名。人工核对后采用。", "studio-repair")
    click("采用建议", "解析 SQL", "确认字段映射")
    trial()
    expect(page.locator("#metric")).to_have_text("1")
    cue(38, 2, "Same evidence, verified count of one. Submit it for review.", "原样本、清单和预期值都保留。复验为 1，提交审核。", "studio-verified")
    submit()
    cue(43, 3, "The reviewer checks the SQL and evidence status before approving.", "业务审核核对 SQL、唯一键及核验状态，再批准发布。", "studio-review")
    approve()
    roles["consumer"] = demo.admin("member-save", name="reader.wu", role="consumer",
                                    product=NAME, scope="S001")["key"]
    verify("1.0.0", 1)
    cue(49, 3, "A reader granted S001 sees one. Both API clients confirm it.", "管理员授权该产品的 S001。消费成员与两种协议都查到 1。")
    login("developer")
    click("继续编辑")
    fill("version", "1.1.0")
    fill("purpose", "按仓库和日期统计全部已登记入库单，含待处理")
    fill("sql", (SAMPLE/"all.sql").read_text())
    click("解析 SQL")
    evidence()
    fill("expected", "2")
    trial()
    expect(page.locator("#metric")).to_have_text("2")
    cue(56, 3, "A new requirement now includes pending receipts. Trial 1.1.0 with a new reference.", "业务方明确改为统计全部登记单。新版预期 2，试跑符合新口径。")
    submit()
    expect(page.locator("dialog")).to_contain_text("业务口径")
    cue(63, 3, "Compare both definitions. Notify clients before changing meaning.", "审核人对比新旧口径及 SQL。即使接口不变，也要通知消费方。", "studio-diff")
    approve()
    verify("1.1.0", 2)
    cue(69, 4, "After approval, the same request returns two on all three paths.", "批准后，同一请求在三个入口都得到 2。")
    login("operator")
    page.locator('[data-product="stock.receipts"]').click()
    idle()
    cue(74, 4, "Operations can inspect the deployment history and restore a compatible version.", "运维核对发布人和版本，回滚到兼容的旧版。", "studio-history")
    click("回滚版本", "确认回滚")
    verify("1.0.0", 1)
    cue(80, 4, "The previous definition is active again. The reader sees one.", "旧版恢复生效。消费端重新查询后又得到 1。")
    rows = "".join(f"<tr><td>{stage}</td><td>{escape(v)}</td><td>{n}</td><td>{n}</td><td>{n}</td></tr>"
                   for stage, (v, n, _) in zip(["发布 · Publish", "升级 · Update", "回滚 · Restore"], results))
    page.set_content("""<style>body{background:#10223b;color:white;padding:120px 95px;font:29px system-ui}
        b{color:#8ae1d6}h1{margin:30px 0 55px}table{font:32px system-ui;width:100%;text-align:left}
        td,th{border-bottom:1px solid #476380;padding:25px 0}th{font-size:26px;color:#97d9ff}
        p{font-size:24px;color:#bccfe6}</style><b>DATUMPACT　/　STUDIO　　S001　·　2026-12-16</b>
        <h1>stock.receipts　 /　 receipt_count</h1><table>
        <tr><th>操作 / Action</th><th>版本 / Version</th><th>消费端 / Reader</th><th>REST</th><th>MCP</th></tr>"""
        + rows + "</table><p>本机实测 · 合成数据　 /　 Verified local queries on synthetic data</p>")
    cue(90, 4, "Replay the same request after each decision. Keep approvals and rollback visible.", "同一产品，三个入口。每次发布与回滚后，用原请求重新验证。")
    return timeline, monotonic()-started


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--screens", type=Path)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    with console() as (home, url), sync_playwright() as pw:
        browser = pw.chromium.launch()
        size = dict(width=1440, height=960)
        context = browser.new_context(locale="zh-CN", viewport=size, record_video_dir=WORK, record_video_size=size)
        page = context.new_page()
        page.set_default_timeout(8000)
        cues = run(page, Demo(home, url), home, args.quick, args.screens)
        context.close()
        page.video.save_as(WORK/"session.webm")
        page.video.delete()
        browser.close()
        (WORK/"timeline.json").write_text(json.dumps(cues))
