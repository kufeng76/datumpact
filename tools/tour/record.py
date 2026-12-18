"""Record the real Chromium session in a fresh workspace. Run from the source root."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

OUT = Path("var/tour")
PYTHON = sys.executable
ENV = dict(os.environ, PYTHONPATH="src")


def output(*args):
    return subprocess.check_output([PYTHON, *args], env=ENV, text=True, timeout=60)


def tour(page, url, home):
    start = monotonic()
    cues = []
    quick = "--quick" in sys.argv

    def cue(seconds, chapter, en, zh):
        cues.append([round(monotonic() - start, 3), chapter, en, zh])
        print(len(cues), en, flush=True)
        page.wait_for_timeout(80 if quick else seconds * 1000)

    def terminal(command, lines):
        # Only show selected stdout. Shell history and the launch URL stay off screen.
        page.set_content("""<body style="background:#102140;color:white;padding:100px 64px">
        <div style="font:600 26px system-ui;color:#92d9ff;letter-spacing:4px">DATUMPACT　 /　 LOCAL DEMO</div>
        <pre style="font:29px/1.8 Menlo,monospace;margin-top:105px;color:#70e9cb"></pre>
        <pre style="font:29px/1.95 Menlo,monospace;color:#f4f6ff"></pre></body>""")
        page.locator("pre").first.evaluate("(e,t)=>e.textContent=t", "$ " + command)
        page.locator("pre").last.evaluate("(e,t)=>e.textContent=t", lines)

    def point(item):
        item.scroll_into_view_if_needed()
        item.evaluate("""e=>{
          const r=e.getBoundingClientRect(), dot=document.getElementById('tour-pointer');
          (document.querySelector('dialog[open]') || document.body).append(dot);
          dot.style.left=(r.x+Math.min(24,r.width/2))+'px';
          dot.style.top=(r.y+r.height/2)+'px';
          dot.animate([{boxShadow:'0 0 0 0 #3065ffcc'}, {boxShadow:'0 0 0 22px #3065ff00'}],650)
        }""")
        page.wait_for_timeout(50 if quick else 550)

    def click(label):
        item = page.get_by_role("button", name=label, exact=True)
        point(item)
        item.click()
        page.evaluate("document.body.append(document.getElementById('tour-pointer'))")
        expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")

    def metric(value):
        expect(page.locator("#metric")).to_have_text(value)

    rows = [json.loads(x) for x in output("-m", "dpr", "demo").splitlines()]
    terminal("PYTHONPATH=src .venv/bin/python -m dpr demo",
             "\n".join(f'{r["scenario"]}    {r["status"]:16} {r.get("data", r.get("rule", r["stage"]))}'
                       for r in rows))
    cue(7, 1, "Can the team report zero overdue projects?", "项目日报里，能写「延期 0 项」吗？")
    cue(7, 1, "Run the demo after uv sync --locked --no-dev. Here are six results, shortened.", "同步依赖后运行 demo。这里摘录六行结果的关键字段。")
    cue(6, 1, "D06 has a count. D04 has no manifest. S009 is outside our access scope.", "D06 有数字，D04 缺清单，S009 超出授权范围。")
    terminal("PYTHONPATH=src .venv/bin/python -m dpr console", "")
    cue(5, 1, "Start the local console. All records in this tour are synthetic.", "启动本机控制台。全程使用合成数据。")
    page.add_init_script(f"sessionStorage.setItem('dpr-key',{json.dumps((home/'console.key').read_text().strip())})")
    page.goto(url)
    metric("2")
    page.evaluate("""()=>{
      const d=document.createElement('div'); d.id='tour-pointer';
      d.style.cssText='pointer-events:none;position:fixed;z-index:99999;border:3px solid white;background:#315fe8;width:18px;height:18px;border-radius:50%;transform:translate(-50%,-50%);left:770px;top:314px;transition:left .32s,top .32s';
      document.body.append(d)
    }""")
    cue(4, 2, "D01 · Two overdue projects passed all checks.", "D01 通过全部检查，确认延期 2 项。")
    scope = page.get_by_label("查询范围")
    point(scope)
    scope.select_option("D06")
    click("运行查询")
    metric("0")
    cue(5, 2, "D06 · The batch reconciles. Zero is valid.", "D06 清单对账通过，可以报告 0 项。")
    click("清单缺失")
    click("运行查询")
    expect(page.locator("#decision")).to_contain_text("NOT_READY")
    expect(page.locator("#metric")).to_have_count(0)
    cue(4, 2, "Same department. Remove the manifest and run again.", "同一部门，模拟清单缺失后再次查询。")
    point(page.locator("#decision"))
    cue(4, 2, "NOT_READY · Withhold the number.", "批次未就绪，不能沿用刚才的 0。")
    click("恢复正常")
    metric("0")
    cue(5, 2, "Restore the batch. The verified zero returns.", "恢复正常批次，再次核验得到 0。")
    scope.select_option("D01")
    click("对账不符")
    click("运行查询")
    expect(page.locator("#decision")).to_contain_text("CHECK_FAILED")
    expect(page.locator("#metric")).to_have_count(0)
    cue(7, 2, "D01 · Delivered rows differ from the manifest. Check the reconcile rule.", "D01 实到与应到不符。按 reconcile 规则排查。")
    click("恢复正常")
    metric("2")
    cue(5, 2, "Only OK carries data. Keep the trace ID when investigating a failure.", "只有 OK 带 data。排查失败时留意追踪 ID。")
    click("新建数据产品")
    click("收费站通行量")
    expect(page.locator("#name")).to_have_value("sandbox.volume")
    cue(6, 3, "Now build a daily traffic count from the station template.", "用收费站模板制作每日通行量产品。")
    point(page.locator("#sql"))
    cue(7, 3, "This COUNT uses a station and a date. Review the SQL and table definition.", "核对 SQL 和表结构。按站点、日期统计通行车次。")
    click("解析 SQL")
    cue(6, 3, "Check how the fields map to request parameters and vehicle_count.", "检查字段如何映射到请求参数和输出指标。")
    point(page.locator("#manifest"))
    cue(7, 3, "The independent manifest expects three rows for S001. Never infer this from the sample.", "独立清单声明 S001 应到 3 条。不能从样本倒推。")
    click("确认字段映射")
    cue(6, 3, "Review the event key, ready state, date and station.", "确认事件唯一键、就绪状态、日期和站点。")
    click_box = page.get_by_label("口径与依据已确认")
    point(click_box)
    click_box.check()
    click("验证并试跑")
    metric("3")
    cue(7, 3, "The trial returns three passages. Inspect the four checks and the draft files.", "试跑得到 3 车次。核对四项检查和草案文件。")
    click("审核发布")
    cue(6, 3, "Review this synthetic version before activating it locally.", "审核当前合成样例版本，再在本机启用。")
    page.get_by_label("已审核当前版本").check()
    click("确认发布")
    metric("3")
    expect(page.locator("main h1")).to_contain_text("收费站通行车次")
    cue(6, 3, "sandbox.volume is live in this local workspace.", "sandbox.volume 已在本机工作区发布。")
    click("接入示例")
    cue(7, 4, "Use the consumer credential for this workspace. Keep the admin key private.", "接入时读取本工作区的消费令牌，单独保管管理密钥。")
    cue(6, 4, "REST posts to the product URL. MCP calls query_product with the same parameters.", "REST 请求产品地址，MCP 用相同参数调用 query_product。")
    result = output("tools/tour/query.py", str(home), str(urlsplit(url).port))
    page.goto("about:blank")
    terminal(".venv/bin/python tools/tour/query.py", result)
    cue(7, 4, "Both clients get three passages from our new product. Shown with default paths.", "新产品通过两种协议都返回 3 车次。画面展示默认路径用法。")
    result = output("tools/demo_m2.py")
    assert "PASS M2 REST + MCP 6/6" in result
    terminal("uv run --offline --locked python tools/demo_m2.py", result)
    cue(7, 4, "A separate temporary host checks six built-in cases over both protocols.", "独立临时宿主通过两种协议复核六个内置场景。")
    cue(6, 4, "Handle NOT_READY and CHECK_FAILED explicitly. Never fill in zero.", "单独处理未就绪与对账失败，不能补零。")
    cue(7, 4, "Try it yourself. Start with D06 and D04 in the quickstart.", "打开快速指南，亲自比较 D06 和 D04。")
    (OUT / "timeline.json").write_text(json.dumps([cues, monotonic()-start]))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        home = Path(temp) / "console"
        cmd = [PYTHON, "-m", "dpr", "console", "--workspace", str(home), "--port", "0", "--no-open"]
        with subprocess.Popen(cmd, env=ENV, stdout=subprocess.PIPE, text=True) as proc:
            try:
                url = json.loads(proc.stdout.readline())["url"]
                browser = pw.chromium.launch()
                size = {"width": 1440, "height": 960}
                context = browser.new_context(locale="zh-CN", viewport=size, record_video_dir=temp,
                                              record_video_size=size, service_workers="block")
                context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url + "/") else r.abort())
                page = context.new_page()
                page.set_default_timeout(6000)
                tour(page, url, home)
                context.close()
                page.video.save_as(OUT / "session.webm")
                browser.close()
            finally:
                proc.terminate()


if __name__ == "__main__":
    main()
