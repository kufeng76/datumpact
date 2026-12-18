"""Exercise Studio verification, proposal repair and review against synthetic samples."""
import json
from playwright.sync_api import expect


def exercise_review(page, url, home, shots):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type in ("error", "warning") else None)
    page.on("request", lambda req: errors.append("external") if not
            req.url.startswith((url + "/", "blob:" + url)) else None)
    page.set_default_timeout(8000)

    def click(label):
        page.get_by_role("button", name=label, exact=True).click()
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")

    def capture(name):
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if shots:
            expect(page.locator("#toast")).to_be_hidden()
            shots.mkdir(exist_ok=True, parents=True)
            page.screenshot(path=shots / (name + ".png"))

    def trial():
        page.get_by_label("口径与依据已确认").check()
        click("验证并试跑")

    page.goto(url)
    assert page.url == url + "/"
    expect(page).to_have_title("数契 · DatumPact")
    page.get_by_label("控制台密钥").fill((home / "console.key").read_text())
    click("进入控制台")
    click("新建数据产品")
    click("项目延期数")
    page.get_by_label("产品标识").fill("studio.validation")
    click("解析 SQL")
    click("确认字段映射")
    page.get_by_label("试跑日期").fill("2026/12/16")
    page.get_by_label("业务预期值").fill("9")
    trial()
    expect(page.locator("#decision")).to_contain_text("INVALID_ARGUMENT")
    capture("repair")
    click("采用格式修复")
    expect(page.get_by_label("试跑日期")).to_have_value("2026-12-16")
    expect(page.get_by_label("口径与依据已确认")).not_to_be_checked()
    trial()
    expect(page.locator("#diagnosis")).to_contain_text("业务预期")
    expect(page.locator("#metric")).to_have_count(0)
    expect(page.get_by_role("button", name="审核发布")).to_have_count(0)
    click("调整预期与参数")
    page.get_by_label("业务预期值").fill("2")
    trial()
    expect(page.locator("#suite")).to_contain_text("10 / 10")
    click("展开测试")
    page.locator("#suite").scroll_into_view_if_needed()
    capture("suite")
    with page.expect_download() as saved:
        click("下载报告")
    report = json.loads(saved.value.path().read_text())
    assert len(report["cases"]) == 10 and report["passed"] and "P01" not in str(report)
    assert not errors, errors
    print("PASS M5.3 · repair, recheck, expectation, cases, redacted report")

    def approve():
        click("审核发布")
        page.get_by_label("已审核当前版本").check()
        click("确认发布")

    approve()
    click("版本管理")
    click("创建新版本")
    page.get_by_label("产品版本").fill("1.1.0")
    page.get_by_label("指标名称与口径").fill("执行中项目计数")
    page.get_by_label("查询 SQL").fill("SELECT COUNT(*) AS overdue_count FROM project_daily "
                                  "WHERE snapshot_date = :day AND dept_id = :dept AND status = 'ACTIVE'")
    click("解析 SQL")
    click("确认字段映射")
    page.get_by_label("业务预期值").fill("3")
    trial()
    click("审核发布")
    expect(page.locator("dialog")).to_contain_text("1.0.0")
    expect(page.locator("dialog")).to_contain_text("1.1.0")
    expect(page.locator("dialog")).to_contain_text("planned_end_date")
    capture("review")
    click("退回修改")
    page.get_by_label("退回原因").select_option("semantics")
    click("确认退回")
    expect(page.get_by_role("button", name="审核发布")).to_have_count(0)
    expect(page.get_by_label("查询 SQL")).to_have_value(
        "SELECT COUNT(*) AS overdue_count FROM project_daily WHERE snapshot_date = :day AND dept_id = :dept AND status = 'ACTIVE'")
    page.get_by_label("指标名称与口径").fill("按部门统计执行中项目")
    click("解析 SQL")
    click("确认字段映射")
    trial()
    approve()
    expect(page.locator("#metric")).to_have_text("3")
    click("版本管理")
    expect(page.locator("main")).to_contain_text("口径待核实")
    page.get_by_label("基准版本").select_option("1.0.0")
    page.get_by_label("目标版本").select_option("1.1.0")
    click("对比版本")
    expect(page.locator("dialog")).to_contain_text("planned_end_date")
    expect(page.locator("dialog")).to_contain_text("按部门统计执行中项目")
    capture("compare")
    page.set_viewport_size({"width": 390, "height": 844})
    capture("compare-mobile")
    assert page.locator("dialog").evaluate("node=>node.scrollWidth<=node.clientWidth")
    click("知道了")
    page.set_viewport_size({"width": 1440, "height": 960})
    click("创建新版本")
    sql = page.get_by_label("查询 SQL")
    sql.fill(sql.input_value().replace("overdue_count", "active_count"))
    click("解析 SQL")
    click("确认字段映射")
    trial()
    click("审核发布")
    page.get_by_label("已审核当前版本").check()
    publish = page.get_by_role("button", name="确认发布")
    expect(publish).to_be_disabled()
    page.get_by_label("已核对不兼容变更和回滚限制").check()
    expect(publish).to_be_enabled()
    click("取消")
    assert not errors, errors
    print("PASS M6.2 · diff, return, retry, approval, decision history, mobile")
