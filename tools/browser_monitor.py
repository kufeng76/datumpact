"""Run a real consumer query, then triage its redacted trace in Chromium."""
from playwright.sync_api import expect


def exercise_monitor(page, url, home, shots):
    errors = []
    page.set_default_timeout(6000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type in ("warning", "error") else None)
    page.on("request", lambda req: errors.append("external") if not req.url.startswith(url + "/") else None)

    def idle():
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()
        idle()

    def capture(name):
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#toast")).to_be_hidden()
        if shots:
            shots.mkdir(exist_ok=True, parents=True)
            page.screenshot(path=shots / (name + ".png"))

    product = "project.overdue_count"

    def invoke(dept, code):
        response = page.request.post(url + "/v1/products/" + product + "/query",
                                     headers={"Authorization": "Bearer " + (home / "consumer.key").read_text()},
                                     data=dict(day="2026-12-16", dept=dept))
        assert response.status == code
        return response.json()["trace_id"]

    page.goto(url)
    assert page.url == url + "/"
    expect(page).to_have_title("数契 · DatumPact")
    page.get_by_label("控制台密钥").fill((home / "console.key").read_text())
    click("进入控制台")
    for _ in range(8):
        invoke("D06", 200)
    invoke("D09", 403)
    invoke("D04", 409)
    trace = invoke("D03", 422)
    click("运行监控")
    page.get_by_label("监控产品").select_option(product)
    idle()
    page.get_by_label("时间范围").select_option("1")
    idle()
    expect(page.locator("#issues")).to_contain_text("reconcile")
    total = int(page.locator("#calls").inner_text())
    assert total >= 11
    capture("monitor")
    page.get_by_label("监控版本").select_option("1.0.0")
    idle()
    expect(page.locator("#calls")).to_have_text(str(total))
    page.locator(".ops-status").filter(has_text="授权拒绝").click()
    idle()
    expect(page.locator("#records")).to_contain_text("授权拒绝")
    expect(page.locator("#records")).not_to_contain_text("检查失败")
    click("清除筛选")
    click("下一页")
    expect(page.locator("#records")).to_contain_text("第 2 页")
    click("上一页")
    click("查看健康")
    page.get_by_label("授权范围").select_option("D03")
    click("读取观测")
    expect(page.locator("dialog")).to_contain_text("CHECK_FAILED")
    page.get_by_label("授权范围").select_option("D01")
    expect(page.locator("dialog")).not_to_contain_text("CHECK_FAILED")
    click("关闭")
    page.locator("#issues .ops-row").filter(has_text="reconcile").get_by_role("button", name="查看记录").click()
    idle()
    expect(page.locator("#records")).to_contain_text("reconcile")
    click("清除筛选")
    page.get_by_label("追踪 ID").fill(trace)
    click("查找")
    expect(page.locator("#records")).to_contain_text("共 1 条")
    click("详情")
    expect(page.locator("dialog")).to_contain_text(trace)
    expect(page.locator("dialog")).not_to_contain_text("D03")
    capture("monitor-trace")
    click("确认已查看")
    expect(page.locator("#records")).to_contain_text("已确认")
    expect(page.locator("#calls")).to_have_text(str(total))
    invoke("D03", 422)
    click("刷新")
    expect(page.locator("#calls")).to_have_text(str(total + 1))
    click("仅看待确认")
    expect(page.locator("#records")).to_contain_text("待确认")
    expect(page.locator("#records")).not_to_contain_text("已确认")
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.scrollTo(0,0)")
    capture("monitor-mobile")
    page.locator("#records").scroll_into_view_if_needed()
    capture("monitor-mobile-records")
    click("产品菜单")
    click("运行监控")
    expect(page.locator("aside")).to_be_hidden(timeout=1500)
    click("产品菜单")
    click("Studio 工作台")
    expect(page.get_by_role("heading", name="产品目录")).to_be_visible()
    assert not errors, errors
    print("PASS M6.3 · REST, filters, trend, pagination, health, drill-down, acknowledgement, mobile")
