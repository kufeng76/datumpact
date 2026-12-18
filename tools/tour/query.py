"""Read-only comparison of a locally published wizard product over HTTP and MCP."""
import asyncio
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def query(home, port):
    token = (home / "consumer.key").read_text().strip()
    product = "sandbox.volume"
    params = {"pass_date": "2026-12-16", "station_id": "S001"}
    print(product, json.dumps(params))
    request = Request(f"http://127.0.0.1:{port}/v1/products/{product}/query",
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      data=json.dumps(params).encode())
    with build_opener(ProxyHandler({})).open(request, timeout=10) as reply:
        rest = json.load(reply)
        print("REST", reply.status, rest["status"], rest.get("data"))
    server = StdioServerParameters(command=sys.executable, args=["-m", "dpr", "--home", str(home), "mcp"],
                                   env={"PYTHONPATH": "src", "DPR_TOKEN": token})
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()
        rpc = await session.call_tool("query_product", {"product_id": product, "parameters": params})
        result = json.loads(rpc.content[0].text)
        print("MCP query_product", result["status"], result.get("data"))
    for row in (rest, result):
        assert row["status"] == "OK" and row["data"] == {"vehicle_count": 3}
        row.pop("trace_id")
        row.pop("duration_ms")
    assert rest == result


if __name__ == "__main__":
    workspace = Path(sys.argv[1] if len(sys.argv) > 1 else "var/console")
    asyncio.run(asyncio.wait_for(query(workspace, int(sys.argv[2]) if len(sys.argv) > 2 else 8787), 30))
