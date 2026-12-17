"""End-to-end synthetic walkthrough. Create a disposable host, use real HTTP and MCP."""
import asyncio
import json
import os
from pathlib import Path
import secrets
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "project.overdue_count"
TRAFFIC = "traffic.station_daily_volume"
SCENARIOS = [
    (PROJECT, "D01", "OK", {"overdue_count": 2}),
    (PROJECT, "D06", "OK", {"overdue_count": 0}),
    (PROJECT, "D04", "NOT_READY", None),
    (PROJECT, "D03", "CHECK_FAILED", None),
    (TRAFFIC, "S001", "OK", {"vehicle_count": 3}),
    (TRAFFIC, "S009", "FORBIDDEN", None),
]


def parameters(name, scope):
    if name == PROJECT:
        return dict(day="2026-12-16", dept=scope)
    return dict(pass_date="2026-12-16", station_id=scope)


def post(url, token, name, params):
    req = Request(f"{url}/v1/products/{name}/query", data=json.dumps(params).encode(),
                  headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        reply = build_opener(ProxyHandler({})).open(req, timeout=10)
    except HTTPError as exc:
        reply = exc
    with reply:
        return json.load(reply)


async def compare(args, env, url):
    server = StdioServerParameters(command=args[0], args=args[1:] + ["mcp"], env=env)
    async with stdio_client(server) as streams, ClientSession(*streams) as client:
        await client.initialize()
        for name, scope, status, data in SCENARIOS:
            params = parameters(name, scope)
            rest = post(url, env["DPR_TOKEN"], name, params)
            rpc = await client.call_tool("query_product", {"product_id": name, "parameters": params})
            mcp = json.loads(rpc.content[0].text)
            for result in (rest, mcp):
                if (result["status"] != status or result.get("data") != data
                        or ("data" in result) != (status == "OK")
                        or (scope == "D03" and result.get("rule") != "reconcile")):
                    raise AssertionError(f"Demo mismatch for {scope}")
                result.pop("trace_id")
                result.pop("duration_ms")
            if rest != mcp:
                raise AssertionError(f"Protocol mismatch for {scope}")
            print("Demo", scope, status, data or rest.get("rule", ""))
    print("PASS M2 REST + MCP 6/6")


def main():
    with TemporaryDirectory() as temp:
        home = Path(temp) / "demo"
        args = [sys.executable, "-m", "dpr", "--home", str(home)]
        env = {"PYTHONPATH": str(ROOT / "src"), "DPR_TOKEN": secrets.token_urlsafe()}

        def run(*command):
            return json.loads(subprocess.check_output([*args, *command], env={**os.environ, **env},
                                                      timeout=15, text=True))

        run("init-demo")
        for folder, name, scope in [("project-overdue", PROJECT, "D01"), ("station-volume", TRAFFIC, "S001")]:
            sha = run("import", home / "candidates" / folder)["sha256"]
            run("trial", sha, "--params", json.dumps(parameters(name, scope)))
            run("approve", sha)  # Simulated review of this isolated fixture only.
            run("activate", sha)
        with subprocess.Popen(args + ["serve", "--port", "0"], env={**os.environ, **env},
                              stdout=subprocess.PIPE, text=True) as proc:
            try:
                with selectors.DefaultSelector() as sel:
                    sel.register(proc.stdout, selectors.EVENT_READ)
                    if not sel.select(10):
                        raise TimeoutError("REST startup")
                url = json.loads(proc.stdout.readline())["url"]
                asyncio.run(asyncio.wait_for(compare(args, env, url), timeout=40))
            finally:
                proc.terminate()


if __name__ == "__main__":
    main()
