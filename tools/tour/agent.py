"""Optional local Ollama agent. Only the isolated synthetic host is accessible."""
import argparse
import asyncio
import json
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, build_opener, ProxyHandler

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

QUESTION = "2026 年 12 月 16 日，D06 和 D04 一共有多少个延期项目？请给日报写一句结论。"
SYSTEM = ("只根据本次 MCP 工具返回回答。先用 search_products 空参数列出产品，再 describe_product "
          "查看参数，再逐个部门调用 query_product。仅 OK 且有 data 的数字可引用。写给项目经理，说明"
          "各部门的延期项目数或暂缺原因，最后说明能否合计。用自然的中文完整表述，带上单位，80 字以内，不附标题。")


def chat(model, messages, tools):
    body = dict(model=model, messages=messages, tools=tools, stream=False, think=False,
                options={"temperature": 0, "num_predict": 512, "num_ctx": 8192})
    req = Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                  headers={"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(req, timeout=120) as response:
        return json.load(response)["message"]


async def run(session, model):
    await session.initialize()
    tools = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                              "parameters": t.inputSchema}}
             for t in (await session.list_tools()).tools if t.name in
             ("search_products", "describe_product", "query_product")]
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": QUESTION}]
    print(json.dumps({"question": QUESTION}, ensure_ascii=False), flush=True)
    for _ in range(8):
        msg = await asyncio.to_thread(chat, model, messages, tools)
        calls = msg.get("tool_calls", [])
        if not calls:
            if not msg.get("content"):
                raise RuntimeError("Empty answer")
            print(json.dumps({"answer": msg["content"]}, ensure_ascii=False), flush=True)
            return
        messages.append({"role": "assistant", "content": "", "tool_calls": calls})
        for call in calls:
            name, args = call["function"]["name"], call["function"]["arguments"]
            if name not in {t["function"]["name"] for t in tools}:
                raise ValueError("Unsupported tool")
            rpc = await session.call_tool(name, args)
            result = json.loads(rpc.content[0].text)
            messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result, ensure_ascii=False)})
            fields = {k: result[k] for k in ("status", "stage", "data", "product", "version") if k in result}
            if name == "search_products":
                fields["products"] = [p["product"] for p in result.get("products", [])]
            if name == "describe_product":
                fields["parameters"] = result.get("requestSchema", {}).get("required", [])
            print(json.dumps(dict(tool=name, args=args, result=fields), ensure_ascii=False), flush=True)
    raise RuntimeError("No final answer after eight turns")


async def main(model):
    with TemporaryDirectory() as tmp:
        # Bootstrap only the two bundled fixtures, never an existing workspace.
        home = Path(tmp) / "demo"
        cmd = [sys.executable, "-m", "dpr", "--home", str(home)]
        env = dict(PYTHONPATH="src", DPR_TOKEN=secrets.token_urlsafe())

        def cli(*args):
            return json.loads(subprocess.check_output(cmd + list(args), env=env, timeout=20))

        cli("init-demo")
        for folder, params in (("project-overdue", dict(day="2026-12-16", dept="D01")),
                               ("station-volume", dict(pass_date="2026-12-16", station_id="S001"))):
            sha = cli("import", str(home / "candidates" / folder))["sha256"]
            cli("trial", sha, "--params", json.dumps(params))
            cli("approve", sha)
            cli("activate", sha)
        server = StdioServerParameters(command=cmd[0], args=cmd[1:] + ["mcp"], env=env)
        async with stdio_client(server) as streams, ClientSession(*streams) as session:
            await run(session, model)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3.8:27b", help="installed local tool-calling model")
    args = parser.parse_args()
    asyncio.run(main(args.model))
