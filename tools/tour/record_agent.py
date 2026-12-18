"""Capture the live local agent client. Show only the public question, tool results and answer."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

HTML = """<!doctype html><meta charset=utf-8><style>
*{box-sizing:border-box}
body{margin:0;background:#0c1a32;color:white;font:30px system-ui;padding:65px 100px}
header,article{display:flex;align-items:center;justify-content:space-between}
header{color:#90ceff;font-size:28px;letter-spacing:1px}
header b{font-size:37px;color:white}
h1{font-size:43px;margin:52px 0 12px}
p{color:#b1c9e8;margin:0 0 38px}
article{background:#172e50;border-radius:13px;padding:21px 32px;margin:12px 0;
font:28px Menlo,monospace;animation:enter .45s ease-out}
@keyframes enter{from{opacity:0;transform:translateY(15px)}}
i{color:#78edc7;font-style:normal}aside{font:600 35px/1.55 system-ui;color:#8bf1d4;margin-top:36px}
footer{position:fixed;bottom:52px;color:#bad0ef;font-size:27px}
</style><header><b>DatumPact　/　MCP</b>Ollama　·　qwen3.8:27b　·　Local demo　/　合成数据</header>
<h1></h1><p>How many overdue projects did D06 and D04 have in total on 16 December 2026?</p>
<main></main><aside>正在查询…　Waiting for the agent…</aside><footer></footer>"""


def show(page, event):
    if "question" in event:
        page.locator("h1").evaluate("(el,text)=>el.textContent=text", event["question"])
    elif "answer" in event:
        page.locator("aside").evaluate("(el,text)=>el.textContent=text", event["answer"])
    else:
        name, args, result = event["tool"], event["args"], event["result"]
        if name == "search_products":
            value = ", ".join(result["products"])
        elif name == "describe_product":
            value = result["product"] + "  v" + result["version"] + "  /  " + ", ".join(result["parameters"])
        else:
            name += "  ·  " + args["parameters"]["dept"]
            value = result["status"] + "   " + (json.dumps(result["data"]) if "data" in result
                                              else "stage = " + result["stage"] + "  /  no data")
        page.evaluate("""([name,value])=>{
          const row=document.createElement('article'), detail=document.createElement('i');
          detail.textContent=value; row.append(name,detail); document.querySelector('main').append(row)
        }""", [name, value])


def record():
    out = Path("var/tour")
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch()
        size = dict(width=1920, height=1080)
        ctx = browser.new_context(viewport=size, record_video_dir=tmp, record_video_size=size)
        page = ctx.new_page()
        page.set_content(HTML)
        events = []
        with subprocess.Popen([sys.executable, "tools/tour/agent.py"], stdout=subprocess.PIPE, text=True) as proc:
            for line in proc.stdout:
                event = json.loads(line)
                events.append(event)
                print(line.strip(), flush=True)
                show(page, event)
                page.wait_for_timeout(4000 if "answer" not in event else 11000)
            assert proc.wait() == 0 and "answer" in events[-1]
        assert [e.get("tool") for e in events[1:-1]] == [
            "search_products", "describe_product", "query_product", "query_product"]
        decisions = {e["args"]["parameters"]["dept"]: e["result"] for e in events[3:5]}
        assert decisions["D06"]["data"] == {"overdue_count": 0}
        assert decisions["D04"]["status"] == "NOT_READY" and "data" not in decisions["D04"]
        assert page.evaluate("document.body.scrollHeight <= innerHeight")
        page.screenshot(path=out / "agent-result.png")
        ctx.close()
        page.video.save_as(out / "agent.webm")
        browser.close()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "0.35", "-i", out / "agent.webm",
                    "-an", "-r", "15", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17",
                    "-movflags", "+faststart", "docs/media/agent.mp4"], check=True)


if __name__ == "__main__":
    record()
