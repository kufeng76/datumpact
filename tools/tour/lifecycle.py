"""Rehearse a compatible order metric change on a disposable loopback console."""
import asyncio
from contextlib import asynccontextmanager, contextmanager
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples/wizard/orders"
NAME = "orders.valid_count"
PARAMS = {"order_date": "2026-12-16", "store_id": "S001"}
STEPS = [("Publish", "1.0.0", 3), ("Upgrade", "1.1.0", 2), ("Rollback", "1.0.0", 3)]


def definition(version):
    sql, purpose = {"1.0.0": ("v1.sql", "已支付订单数（含退款）"),
                    "1.1.0": ("v1_1.sql", "已支付订单数（不含退款）")}[version]
    return dict(profile="station", name=NAME, version=version, purpose=purpose,
                day=PARAMS["order_date"], scope=PARAMS["store_id"], unique="order_id",
                ready="PUBLISHED", confirmed=True, sql=(EXAMPLE / sql).read_text(),
                ddl=(EXAMPLE / "schema.sql").read_text(), csv=(EXAMPLE / "rows.csv").read_text(),
                manifest=(EXAMPLE / "manifest.csv").read_text())


@contextmanager
def console():
    with TemporaryDirectory() as tmp:
        home = Path(tmp).resolve() / "var" / "console"
        cmd = [sys.executable, "-m", "dpr", "console", "--no-open", "--workspace", str(home), "--port", "0"]
        with subprocess.Popen(cmd, cwd=home.parent.parent, stdout=subprocess.PIPE, text=True,
                              env=dict(os.environ, PYTHONPATH=str(ROOT / "src"))) as server:
            try:
                with selectors.DefaultSelector() as sel:
                    sel.register(server.stdout, selectors.EVENT_READ)
                    if not sel.select(20):
                        raise TimeoutError("console startup")
                yield home, json.loads(server.stdout.readline())["url"]
            finally:
                server.terminate()


class Demo:
    def __init__(self, home, url):
        self.url = url
        self.key = (home / "console.key").read_text().strip()
        self.token = (home / "consumer.key").read_text().strip()
        self.http = build_opener(ProxyHandler({}))
        self.server = StdioServerParameters(
            command=sys.executable, args=["-m", "dpr", "--home", str(home), "mcp"],
            env=dict(PYTHONPATH=str(ROOT / "src"), DPR_TOKEN=self.token))

    def post(self, path, body, **headers):
        request = Request(self.url + path, data=json.dumps(body).encode(),
                          headers={"Content-Type": "application/json", **headers})
        try:
            with self.http.open(request, timeout=10) as response:
                return json.load(response)
        except HTTPError as exc:
            raise RuntimeError(f"{path} HTTP {exc.code}: {json.load(exc)}") from exc

    def admin(self, action, **body):
        return self.post("/console/" + action, body, Origin=self.url, **{"X-DPR-Console": self.key})

    @asynccontextmanager
    async def client(self):
        async with stdio_client(self.server) as streams, ClientSession(*streams) as mcp:
            await mcp.initialize()
            yield mcp

    async def query(self, mcp, version, expected):
        # Same product, clients and parameters at every stage. No cached decisions.
        rest = self.post(f"/v1/products/{NAME}/query", PARAMS, Authorization="Bearer " + self.token)
        rpc = await mcp.call_tool("query_product", dict(product_id=NAME, parameters=PARAMS))
        rows = {"REST": rest, "MCP": json.loads(rpc.content[0].text),
                "Console": self.admin("query", name=NAME, parameters=PARAMS)}
        for source, row in rows.items():
            if (row.get("status") != "OK" or row.get("product") != NAME or row.get("version") != version
                    or row.get("data") != {"order_count": expected} or not row.get("trace_id")):
                raise ValueError(f"{source}: unexpected decision for {version}")
            print(source, row["version"], row["status"], row["data"]["order_count"], row["trace_id"])
        return rows


async def exercise(demo):
    async with demo.client() as mcp:
        contract = None
        for stage, version, count in STEPS:
            print("\n" + stage, NAME, version)
            if stage == "Rollback":
                demo.admin("rollback", name=NAME, version="1.1.0")
            else:
                spec = definition(version)
                trial = demo.admin("preview", spec=spec)
                if not trial["proof"] or trial["result"].get("data") != {"order_count": count}:
                    raise ValueError("Unexpected trial outcome")
                # Simulated human review of bundled, synthetic orders only.
                demo.admin("publish", spec=spec, proof=trial["proof"], reviewed=True)
            desc = await mcp.call_tool("describe_product", {"product_id": NAME})
            detail = json.loads(desc.content[0].text)
            schema = (detail["requestSchema"], detail["output"])
            if contract is not None and contract != schema:
                raise ValueError("Input or output changed")
            contract = schema
            await demo.query(mcp, version, count)
    print("\nPASS • same request and output schema, same clients, 3 → 2 → 3")


if __name__ == "__main__":
    print("Synthetic orders • temporary workspace • simulated review", PARAMS)
    with console() as (home, url):
        asyncio.run(asyncio.wait_for(exercise(Demo(home, url)), 50))
