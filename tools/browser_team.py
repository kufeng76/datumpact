"""Independent Chromium sessions for local role assignment and handoff."""
from pathlib import Path

from playwright.sync_api import expect


def exercise_team(browser, url, home, shots):
    errors = []
    pages = []

    def login(secret):
        page = browser.new_page(viewport={"width": 1440, "height": 960}, locale="zh-CN")
        pages.append(page)
        page.set_default_timeout(6500)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type in ("error", "warning") else None)
        page.on("request", lambda req: errors.append("external request") if not req.url.startswith(url + "/") else None)
        page.goto(url)
        expect(page).to_have_title("数契 · DatumPact")
        assert page.url == url + "/"
        page.get_by_label("控制台密钥").fill(secret)
        click(page, "进入控制台")
        return page

    def click(page, label):
        page.get_by_role("button", name=label, exact=True).click()
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")

    def capture(page, name):
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#toast")).to_be_hidden()
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=shots / (name + ".png"))

    admin = login((home / "console.key").read_text())
    click(admin, "成员与权限")

    def add(name, role):
        click(admin, "添加成员")
        admin.get_by_label("成员标识").fill(name)
        admin.get_by_label("成员角色").select_option(role)
        if role == "consumer":
            admin.get_by_label("授权产品").select_option("project.overdue_count")
            admin.get_by_label("授权范围").select_option("D06")
        click(admin, "签发密钥")
        key = admin.locator("#issued-key").inner_text()
        click(admin, "已保存密钥")
        assert key not in admin.locator("body").text_content()
        return login(key)

    dev = add("dev.lin", "developer")
    reviewer = add("review.chen", "reviewer")
    operator = add("ops.li", "operator")
    consumer = add("reader.wu", "consumer")
    capture(admin, "team")
    expect(dev.locator("#monitor")).to_be_hidden()
    expect(reviewer.locator("#studio")).to_be_hidden()
    expect(operator.get_by_role("heading", name="运行监控")).to_be_visible()
    expect(consumer.locator("#metric")).to_have_text("0")
    expect(consumer.get_by_label("查询范围").locator("option")).to_have_count(1)
    expect(consumer.locator("#products button")).to_have_count(1)
    expect(consumer.get_by_role("button", name="版本管理")).to_have_count(0)
    expect(consumer.locator("main")).to_contain_text("部门编码")

    def submit():
        click(dev, "新建数据产品")
        click(dev, "项目延期数")
        dev.get_by_label("产品标识").fill("team.overdue")
        click(dev, "解析 SQL")
        click(dev, "确认字段映射")
        dev.get_by_label("口径与依据已确认").check()
        click(dev, "验证并试跑")
        expect(dev.get_by_role("button", name="审核发布")).to_have_count(0)
        click(dev, "提交审核")
        click(dev, "确认提审")
        expect(dev.locator("main")).to_contain_text("team.overdue")

    submit()
    click(reviewer, "刷新列表")
    click(reviewer, "审核候选")
    expect(reviewer.locator("dialog")).to_contain_text("未核验业务预期")
    click(reviewer, "退回修改")
    reviewer.get_by_label("退回原因").select_option("semantics")
    reviewer.get_by_label("修改意见").fill("补充独立预期值")
    click(reviewer, "确认退回")
    click(dev, "刷新列表")
    expect(dev.locator("main")).to_contain_text("口径待核实")
    expect(dev.locator("main")).to_contain_text("补充独立预期值")
    click(dev, "打开退回草稿")
    expect(dev.locator("#name")).to_have_value("team.overdue")
    click(dev, "解析 SQL")
    expect(dev.locator("#csv")).to_have_value("")
    expect(dev.locator("#manifest")).to_have_value("")
    sample = Path(__file__).resolve().parents[1] / "examples/wizard/project"
    dev.locator("#csv").fill((sample / "rows.csv").read_text())
    dev.locator("#manifest").fill((sample / "manifest.csv").read_text())
    click(dev, "确认字段映射")
    expect(dev.locator("#expected")).to_have_value("")
    dev.locator("#expected").fill("2")
    dev.get_by_label("口径与依据已确认").check()
    click(dev, "验证并试跑")
    click(dev, "提交审核")
    click(dev, "确认提审")
    click(reviewer, "刷新列表")
    click(reviewer, "审核候选")
    for status in ("契约测试 9 项通过", "已核验业务预期", "当前样本通过"):
        expect(reviewer.locator("dialog")).to_contain_text(status)
    capture(reviewer, "team-review")
    expect(reviewer.get_by_role("button", name="确认发布")).to_be_disabled()
    reviewer.get_by_label("已审核当前版本").check()
    click(reviewer, "确认发布")
    click(dev, "刷新列表")
    expect(dev.locator("main")).to_contain_text("已批准")
    expect(dev.locator("main")).to_contain_text("review.chen")
    click(operator, "刷新")
    operator.locator('[data-product="team.overdue"]').click()
    expect(operator.get_by_role("button", name="停用产品")).to_be_visible()
    expect(operator.get_by_role("button", name="运行查询")).to_have_count(0)
    admin.set_viewport_size({"width": 390, "height": 844})
    for selector in ("#crumb", "#account"):
        assert admin.locator(selector).evaluate("el => el.scrollWidth <= el.clientWidth"), selector
    capture(admin, "team-mobile")
    admin.locator(".member-row").filter(has_text="reader.wu").get_by_role("button", name="撤销").click()
    click(admin, "确认撤销")
    expect(admin.locator(".member-row")).to_have_count(3)
    click(operator, "退出登录")
    expect(operator.locator("#secret")).to_be_visible()
    # A previously open tab must lose access on its next request.
    with consumer.expect_response("**/console/query") as rejected:
        consumer.get_by_role("button", name="运行查询").click()
    assert rejected.value.status == 403
    expect(consumer.locator("#secret")).to_be_visible()
    expect(consumer.locator("#metric")).to_have_count(0)
    # Chromium logs the single deliberately rejected request above.
    unexpected = [e for e in errors if "403 (Forbidden)" not in e]
    assert not unexpected and len(errors) <= 1, errors
    for page in pages:
        page.close()
    print("PASS M6.4 · five isolated sessions, grant, scoped zero, handoff, return, approval, operations, revoke, logout")
