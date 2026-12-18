"""Record live wizard operations and render the three actual responses side by side."""
import argparse
import asyncio
from html import escape
import json
from pathlib import Path
from time import monotonic

from playwright.async_api import async_playwright, expect

from lifecycle import Demo, EXAMPLE, STEPS, console, definition

OUT = Path("var/tour")


async def capture(mode, quick):
    work = OUT / mode
    work.mkdir(parents=True, exist_ok=True)
    cues = []
    with console() as (home, url):
        demo = Demo(home, url)
        async with async_playwright() as pw, demo.client() as client:
            browser = await pw.chromium.launch()
            size = dict(width=1440, height=960)
            context = await browser.new_context(locale="zh-CN", viewport=size, record_video_dir=str(work),
                                                record_video_size=size)
            p = await context.new_page()
            p.set_default_timeout(5500)
            start = monotonic()

            async def cue(n, section, en, zh):
                if n == 0:
                    return
                print(mode, section, en, flush=True)
                cues.append([round(monotonic() - start, 3), section, en, zh])
                await p.wait_for_timeout(80 if quick else n * 1000)

            async def click(name):
                b = p.get_by_role("button", name=name, exact=True)
                await b.hover()
                await p.wait_for_timeout(60 if quick else 350)
                await b.click()
                await expect(p.locator("body")).not_to_have_attribute("aria-busy", "true")

            async def results(i):
                stage, version, expected = STEPS[i]
                rows = await demo.query(client, version, expected)
                # Interpolate only known labels and checked fields from the synthetic host.
                cards = ""
                for source, r in rows.items():
                    cards += f"""<div style="width:31%;padding:35px;background:#182f51;border-radius:18px">
                      <b style="font-size:38px">{source}</b>
                      <div style="font-size:28px;margin:20px 0;color:#9fc8ff">v{r['version']}　{r['status']}</div>
                      <b style="font-size:100px;color:#6de9c4">{r['data']['order_count']}</b>
                      <div style="font:27px monospace">order_count</div>
                      <div style="font:22px monospace;margin-top:48px;color:#b7cce3">trace {r['trace_id'][:12]}</div>
                    </div>"""
                html = f"""<div style="color:#9ccaff;font:600 30px system-ui">DatumPact　 /　 {stage}　 ·　 {['发布','升级','回滚'][i]}</div>
                  <h1 style="color:white;font:700 60px system-ui;margin:40px 0 8px">orders.valid_count</h1>
                  <div style="font:29px monospace">order_date = 2026-12-16　 /　 store_id = S001</div>
                  <div style="display:flex;justify-content:space-between;margin:60px 0">{cards}</div>
                  <div style="font:30px system-ui;color:#bcd6f8">4 rows received / 4 expected　 ·　 全量对账通过　 ·　 Synthetic demo</div>"""
                await p.evaluate("""html=>{
                  const box=document.createElement('div')
                  box.id='responses'
                  box.style.cssText='position:fixed;inset:0;background:#0b1932;color:white;z-index:10000;padding:68px'
                  box.innerHTML=html.replaceAll('style=', 'data-style=')
                  for (const el of box.querySelectorAll('[data-style]')) el.style.cssText=el.dataset.style
                  document.body.append(box)
                }""", html)
                await p.screenshot(path=work / f"results{i}.png")

            async def publish(i):
                await click("审核发布")
                await cue(8, 3, "Check the definition, SQL and independent expectation before activating.",
                          "核对指标定义、SQL 和独立业务预期，再审核启用。")
                await p.get_by_label("已审核当前版本").check()
                await click("确认发布")
                await expect(p.locator("#product-version")).to_have_text("v" + STEPS[i][1])
                await expect(p.locator("#metric")).to_have_text(str(STEPS[i][2]))

            await p.add_init_script(f"sessionStorage.setItem('dpr-key',{json.dumps(demo.key)})")
            spec = definition("1.0.0")
            if mode == "migration":
                original = escape((EXAMPLE / "original.sql").read_text())
                await p.set_content(f"""<body style="background:#102140;color:#a6ccff;padding:110px 85px;font:32px system-ui">
                    DatumPact　/　orders　 ·　 合成订单
                    <h1 style="color:white">Count paid orders　统计已支付订单</h1>
                    <pre style="color:#83f3d2;font:37px/1.6 monospace">{original}</pre></body>""")
                await cue(10, 1, "Start with a paid order count. The store and date are fixed.",
                          "已有 SQL 统计支付订单，门店和日期写在查询中。")
                await p.locator("pre").evaluate("(el,v)=>el.textContent=v", spec["sql"])
                await cue(10, 1, "Turn two literals into named parameters. Keep the PAID filter.",
                          "把日期和门店改为命名参数，保留支付条件。")
                await p.goto(url)
                await expect(p.locator("#metric")).to_have_text("2")
                await click("新建数据产品")
                await click("从已有 SQL 开始")
                await cue(9, 1, "Start with your SQL. Choose a sandbox scope or load the order example.",
                          "从已有 SQL 开始。选择模拟授权范围，也可直接载入订单示例。")
                for field in ["name", "purpose", "sql", "ddl"]:
                    await p.locator("#" + field).fill(spec[field])
                await cue(11, 1, "Preflight the query and table definition before loading any sample data.",
                          "在导入样本前，先预检单表计数 SQL 和表结构。")
                await click("解析 SQL")
                await p.locator("#csv").fill(spec["csv"])
                await p.locator("#manifest").fill(spec["manifest"])
                await cue(10, 2, "Four orders arrived. One is unpaid and one was refunded.",
                          "四条订单中，一条未支付，另一条已支付后退款。")
                await p.locator("#manifest").focus()
                await cue(10, 2, "The independent manifest expects all four rows, including unpaid orders.",
                          "独立清单应到四条，包含未支付订单。")
                await click("确认字段映射")
                await p.locator("#unique").fill("order_id")
                await p.locator("#ready").fill("PUBLISHED")
                await p.locator("#expected").fill("3" if mode == "migration" else "2")
                await cue(10, 2, "Set PUBLISHED to match the upstream contract. Enter the verified baseline of three.",
                          "核实上游约定后填写 PUBLISHED，再填业务方核定的预期值 3。")
                await p.get_by_label("口径与依据已确认").check()
                await click("验证并试跑")
                await expect(p.locator("#metric")).to_have_text("3")
                await cue(11, 3, "Four rows reconcile. Three paid orders match the reference. Nine probes also pass.",
                          "四条对账通过，三笔支付符合独立预期。另有九项契约测试通过。")
                await publish(0)
                await cue(9, 3, "The local console now queries version 1.0.0.", "工作台已切换到本机发布的 1.0.0。")
                await click("接入示例")
                command = await p.locator(".block pre").first.inner_text()
                assert "var/console" in command and "/tmp/" not in command and "/Users/" not in command
                await cue(10, 4, "Copy the command to verify the current product over REST and MCP.",
                          "复制验证命令，检查当前产品的 REST 与 MCP 结果。")
                await results(0)
                await cue(10, 4, "Three fresh calls agree. Each response has its own trace ID.",
                          "三个入口重新查询，结果一致，各自有独立追踪 ID。")
                await cue(9, 4, "Budget separately for upstream evidence, grants and client testing.",
                          "估算接入工时还要计入上游清单、授权绑定和客户端验证。")
            else:
                # Prepare the same synthetic v1 in a fresh host. No customer workspace.
                proof = demo.admin("preview", spec=spec)["proof"]
                demo.admin("publish", spec=spec, proof=proof, reviewed=True)
                await p.goto(url)
                await p.locator("[data-product='orders.valid_count']").click()
                await expect(p.locator("#metric")).to_have_text("3")
                await results(0)
                await cue(11, 1, "Three paid orders. Version 1.0.0 includes a refunded order.",
                          "三个入口都查到三笔支付订单，其中一笔已退款。")
                await p.locator("#responses").evaluate("el=>el.remove()")
                await click("版本管理")
                await cue(8, 1, "The business now excludes refunds. Keep the request and output fields.",
                          "业务口径改为排除退款。保留原来的请求和输出字段。")
                await click("创建新版本")
                spec = definition("1.1.0")
                for field in ["version", "purpose", "ddl"]:
                    await p.locator("#" + field).fill(spec[field])
                await cue(8, 2, "Create version 1.1.0 with a revised definition.", "创建 1.1.0，更新口径说明。")
                await p.locator("#sql").fill(spec["sql"])
                await p.locator("#sql").evaluate("el=>el.setSelectionRange(el.value.indexOf('AND refunded'),el.value.length)")
                await cue(10, 2, "Add one predicate to the reviewed query. Clients keep their original code.",
                          "只在产品查询里加一行退款过滤，两个客户端的调用代码保持不变。")
                await click("解析 SQL")
                for field in ["csv", "manifest"]:
                    await p.locator("#" + field).fill(spec[field])
                await cue(7, 2, "Use the same four input records and independent manifest.",
                          "继续使用相同的四笔订单和独立清单。")
                await click("确认字段映射")
                await p.locator("#unique").fill("order_id")
                await p.locator("#ready").fill("PUBLISHED")
                await p.locator("#expected").fill("3" if mode == "migration" else "2")
                await p.get_by_label("口径与依据已确认").check()
                await click("验证并试跑")
                await expect(p.locator("#metric")).to_have_text("2")
                await demo.query(client, "1.0.0", 3)
                await cue(8, 3, "Draft returns two. The active version still returns three.", "草案试跑得到两笔。已发布版本仍查到三笔。")
                await publish(1)
                await results(1)
                await cue(11, 3, "Query again. REST, MCP and the console now return two.",
                          "用相同参数重新查询。REST、MCP 和控制台都返回两笔。")
                await p.locator("#responses").evaluate("el=>el.remove()")
                await click("版本管理")
                await click("回滚版本")
                await cue(9, 4, "Review the previous version before rolling back.", "确认回滚到上一个已审核版本。")
                await click("确认回滚")
                await expect(p.locator("#product-version")).to_have_text("v1.0.0")
                await click("查询工作台")
                await expect(p.locator("#metric")).to_have_text("3")
                await results(2)
                await cue(11, 4, "The same requests return three again. The MCP session stayed open.",
                          "同一 MCP 会话和相同请求，重新查到三笔。")
                await cue(7, 4, "If the meaning changes, notify every consumer before release.",
                          "接口兼容仍需通知消费方，确认业务含义可以同步切换。")
            elapsed = monotonic() - start
            await context.close()
            await p.video.save_as(work / "session.webm")
            await p.video.delete()
            await browser.close()
            (work / "timeline.json").write_text(json.dumps([cues, elapsed]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    for mode in ["migration", "versions"]:
        asyncio.run(capture(mode, args.quick))
