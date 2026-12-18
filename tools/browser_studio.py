"""Extra Studio scenarios on the console started by browser_m3.py."""
from zipfile import ZipFile

from playwright.sync_api import expect


DDL = """CREATE TABLE receipts (
    received_on DATE NOT NULL, warehouse TEXT NOT NULL, receipt_id INTEGER NOT NULL,
    phase TEXT NOT NULL)"""
SQL = """SELECT COUNT(*) AS accepted FROM receipts
    WHERE warehouse = :site AND received_on = :biz_day AND phase = 'OK'"""


def exercise_studio(page, url, home, shots):
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda entry: errors.append(entry.text) if entry.type in ("error", "warning") else None)
    page.on("request", lambda req: errors.append("external request") if not req.url.startswith(url + "/") else None)

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")

    def capture(name):
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if shots:
            expect(page.locator("#toast")).to_be_hidden()
            page.screenshot(path=shots / (name + ".png"), full_page=name=="editor")

    page.goto(url)
    assert page.url == url + "/"
    expect(page).to_have_title("数契 · DatumPact")
    page.get_by_label("控制台密钥").fill((home / "console.key").read_text())
    click("进入控制台")
    click("Studio 工作台")
    expect(page.locator("main")).to_contain_text("部门延期项目")
    click("从 SQL 创建")
    page.get_by_label("查询 SQL").fill(SQL)
    page.get_by_label("表结构 DDL").fill(DDL)
    click("生成 DPS 草案")
    expect(page.locator("main details")).to_have_count(5)
    with page.expect_download() as download:
        click("下载草案 ZIP")
    with ZipFile(download.value.path()) as archive:
        assert len(archive.namelist()) == 5 and b"status: draft" in archive.read("product.odps.yaml")
    expect(page.get_by_label("产品标识")).to_have_value("sandbox.accepted")
    page.get_by_label("指标名称与口径").fill("核验入库单数")
    click("保存草稿")
    page.reload()
    expect(page.locator("#metric")).to_have_text("2")
    click("Studio 工作台")
    capture("studio")
    page.get_by_label("筛选目录").fill("核验入库")
    expect(page.locator("main")).not_to_contain_text("部门延期项目")
    click("继续编辑")
    expect(page.get_by_label("查询 SQL")).to_have_value(SQL)
    expect(page.get_by_label("指标名称与口径")).to_have_value("核验入库单数")
    page.get_by_label("产品版本").fill("1.0.1")
    click("保存草稿")
    capture("editor")
    click("解析 SQL")
    expect(page.get_by_label("样本数据 CSV")).to_have_value("")
    page.get_by_label("样本数据 CSV").fill("received_on,warehouse,receipt_id,phase\n2026-12-16,S001,1,OK")
    page.get_by_label("独立批次清单 CSV").fill("received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,1")
    click("确认字段映射")
    page.get_by_label("试跑日期").fill("2026-12-16")
    page.get_by_label("试跑范围").fill("S001")
    page.get_by_label("口径与依据已确认").check()
    page.get_by_label("清单就绪状态").fill("WAIT")
    expect(page.get_by_label("口径与依据已确认")).not_to_be_checked()
    page.get_by_label("清单就绪状态").fill("READY")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#metric")).to_have_text("1")
    click("保存草稿")
    click("Studio 工作台")
    click("本地草稿")
    expect(page.locator("main")).to_contain_text("1.0.1")
    page.set_viewport_size({"width": 390, "height": 844})
    capture("studio-mobile")
    click("删除草稿")
    click("确认删除")
    expect(page.locator("main")).not_to_contain_text("核验入库单数")
    click("从 SQL 创建")
    page.get_by_label("表结构 DDL").fill(DDL)
    click("自然语言辅助")
    page.get_by_label("描述统计需求").fill("按 received_on 和 warehouse 统计 phase 为 OK 的记录数")
    capture("assistant-mobile")
    click("生成建议")
    expect(page.locator("dialog")).to_contain_text("phase = 'OK'")
    expect(page.get_by_label("查询 SQL")).to_have_value("")
    click("取消")
    expect(page.get_by_label("查询 SQL")).to_have_value("")
    page.set_viewport_size({"width": 1440, "height": 960})
    click("生成建议")
    capture("suggestion")
    click("采用建议")
    expect(page.locator("#sql")).to_have_value("SELECT COUNT(*) AS receipts_count FROM receipts\nWHERE received_on = :day\n  AND warehouse = :scope\n  AND phase = 'OK'")
    expect(page.locator("#suggestions details")).to_have_count(5)
    expect(page.get_by_role("button", name="审核发布")).to_have_count(0)
    click("保存草稿")
    # First-time authors often choose the primary action without previewing a ZIP.
    click("从 SQL 创建")
    page.get_by_label("查询 SQL").fill(SQL)
    page.get_by_label("表结构 DDL").fill(DDL)
    click("解析 SQL")
    expect(page.locator("main")).to_contain_text("sandbox.accepted", timeout=1500)
    click("上一步")
    expect(page.get_by_label("产品标识")).to_have_value("sandbox.accepted")
    page.get_by_label("指标名称与口径").fill("仅统计核验通过的入库单")
    click("解析 SQL")
    page.get_by_label("样本数据 CSV").fill("received_on,warehouse,receipt_id,phase\n2026-12-16,S001,1,OK")
    page.get_by_label("独立批次清单 CSV").fill("received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,1")
    click("确认字段映射")
    expect(page.get_by_label("唯一键", exact=True)).to_have_value("receipt_id")
    expect(page.locator("main")).to_contain_text("仅统计核验通过的入库单")
    expect(page.get_by_label("口径与依据已确认")).not_to_be_checked()
    page.get_by_label("试跑日期").fill("2026-12-16")
    page.get_by_label("试跑范围").fill("S001")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#metric")).to_have_text("1")
    assert not errors, errors
    print("PASS Studio · SQL, DPS, catalog, save, reopen, edit, trial, delete, mobile, offline assistant, explicit adoption")


def exercise_model(page, url, home, shots):
    """Explicit, optional local Ollama smoke test. Only synthetic inputs."""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda entry: errors.append(entry.text) if entry.type in ("error", "warning") else None)
    page.set_default_timeout(8000)

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true", timeout=70000)

    page.goto(url)
    page.get_by_label("控制台密钥").fill((home / "console.key").read_text())
    click("进入控制台")
    click("Studio 工作台")
    click("从 SQL 创建")
    page.get_by_label("表结构 DDL").fill(DDL)
    click("自然语言辅助")
    page.get_by_label("生成方式").select_option("model")
    page.get_by_label("描述统计需求").fill("每天按仓库统计入库单数量，只统计 phase 为 OK 的记录，唯一键 receipt_id。")
    click("生成建议")
    expect(page.locator("dialog")).to_contain_text("phase = 'OK'")
    if shots:
        page.screenshot(path=shots / "local-model.png")
    click("采用建议")
    page.get_by_label("产品标识").fill("stock.live_count")
    page.get_by_label("指标名称与口径").fill("入库单计数")
    click("解析 SQL")
    page.get_by_label("样本数据 CSV").fill(
        "received_on,warehouse,receipt_id,phase\n2026-12-16,S001,1,OK\n2026-12-16,S001,2,HOLD")
    click("确认字段映射")
    page.get_by_label("试跑日期").fill("2026-12-16")
    page.get_by_label("试跑范围").fill("S001")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#decision")).to_contain_text("NOT_READY")
    expect(page.get_by_role("button", name="审核发布")).to_have_count(0)
    click("上一步")
    click("上一步")
    page.get_by_label("独立批次清单 CSV").fill("received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,2")
    click("确认字段映射")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#metric")).to_have_text("1")
    click("审核发布")
    page.get_by_label("已审核当前版本").check()
    click("确认发布")
    expect(page.locator("main h1")).to_have_text("入库单计数")
    expect(page.locator("#metric")).to_have_text("1")
    response = page.request.post(url + "/v1/products/stock.live_count/query",
                                 headers={"Authorization": "Bearer " + (home / "consumer.key").read_text()},
                                 data={"day": "2026-12-16", "scope": "S001"})
    assert response.ok and list(response.json()["data"].values()) == [1]
    assert not errors, errors
    print("PASS M5.2 Ollama · suggestion, missing manifest blocked, trial, review, local activation, REST")

    # Change the SQL without changing the intended metric, then explicitly request a repair.
    click("版本管理")
    click("创建新版本")
    page.get_by_label("查询 SQL").fill("SELECT COUNT(*) AS bad_total FROM receipts "
                                  "WHERE received_on = :day AND warehouse = :scope")
    click("解析 SQL")
    click("确认字段映射")
    page.get_by_label("业务预期值").fill("1")
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#diagnosis")).to_contain_text("与业务预期不一致")
    click("辅助修正 SQL")
    page.get_by_label("生成方式").select_option("model")
    page.get_by_label("描述统计需求").fill("每天按仓库统计入库单数量，只统计 phase 为 OK 的记录，唯一键 receipt_id。")
    with page.expect_request("**/console/assist") as sent:
        click("生成建议")
    assert set(sent.value.post_data_json) == {"ddl", "profile", "provider", "request"}
    expect(page.locator("dialog")).to_contain_text("bad_total")
    expect(page.locator("dialog")).to_contain_text("phase = 'OK'")
    if shots:
        page.screenshot(path=shots / "model-repair.png")
    click("采用建议")
    expect(page.get_by_label("产品标识")).to_have_value("stock.live_count")
    expect(page.get_by_label("产品版本")).to_have_value("1.0.1")
    click("解析 SQL")
    expect(page.get_by_label("独立批次清单 CSV")).to_have_value(
        "received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,2")
    click("确认字段映射")
    expect(page.get_by_label("业务预期值")).to_have_value("1")
    expect(page.get_by_label("口径与依据已确认")).not_to_be_checked()
    page.get_by_label("口径与依据已确认").check()
    click("验证并试跑")
    expect(page.locator("#metric")).to_have_text("1")
    expect(page.locator("#suite")).to_contain_text("10 / 10")
    assert not errors, errors
    print("PASS M5.3 Ollama · independent mismatch, explicit SQL correction, unchanged evidence, verified retry")


def exercise_intake(context, url, home):
    for route in [("新建数据产品",), ("Studio 工作台", "从 SQL 创建")]:
        p = context.new_page()
        p.set_default_timeout(5000)

        def click(*names):
            for label in names:
                p.get_by_role("button", name=label, exact=True).click()
                expect(p.locator("body")).not_to_have_attribute("aria-busy", "true")

        p.goto(url)
        p.get_by_label("控制台密钥").fill((home / "console.key").read_text())
        click("进入控制台", *route)
        p.locator("#sql").fill(SQL.split(" AND phase")[0])
        p.locator("#ddl").fill(DDL)
        click("自然语言辅助")
        p.locator("#request").fill("按 received_on 和 warehouse 统计 phase 为 OK 的记录数")
        click("生成建议")
        expect(p.locator("dialog")).to_contain_text("保留原接口")
        click("取消")
        expect(p.locator("#sql")).to_have_value(SQL.split(" AND phase")[0])
        click("解析 SQL")
        expect(p.locator("#name")).to_have_value("sandbox.accepted")
        p.locator("#csv").fill("received_on,warehouse,receipt_id,phase\n2026-12-16,S001,1,OK\n2026-12-16,S001,2,HOLD")
        evidence = "received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,2"
        p.locator("#manifest").fill(evidence)
        click("确认字段映射")
        for field, value in (("day", "2026-12-16"), ("scope", "S001"), ("ready", "READY")):
            expect(p.locator("#"+field)).to_have_value(value)
        p.locator("#ready").fill("WAIT")
        expect(p.locator("#state-hint")).to_contain_text("第 2 行")
        expect(p.locator("#state-hint")).to_contain_text("READY")
        expect(p.locator("#state-hint")).to_contain_text("WAIT")
        p.locator("#ready").fill("READY")
        p.get_by_label("口径与依据已确认").check()
        click("验证并试跑")
        expect(p.locator("#metric")).to_have_text("2")
        expect(p.locator("#verification")).to_contain_text("未核验")
        click("上一步")
        p.locator("#expected").fill("1")
        p.get_by_label("口径与依据已确认").check()
        click("验证并试跑", "辅助修正 SQL")
        p.locator("#request").fill("按 received_on 和 warehouse 统计 phase 为 OK 的记录数")
        click("生成建议")
        expect(p.locator("dialog")).to_contain_text("保留原接口")
        click("采用建议")
        sql = p.locator("#sql").input_value()
        assert all(t in sql for t in ("AS accepted", ":site", ":biz_day", "phase = 'OK'"))
        click("解析 SQL")
        expect(p.locator("#manifest")).to_have_value(evidence)
        click("确认字段映射")
        expect(p.locator("#expected")).to_have_value("1")
        p.get_by_label("口径与依据已确认").check()
        click("验证并试跑")
        expect(p.locator("#metric")).to_have_text("1")
        expect(p.locator("#verification")).to_contain_text("符合预期")
        p.close()
    print("PASS both SQL routes, evidence hints, independent business check and compatible repair")
