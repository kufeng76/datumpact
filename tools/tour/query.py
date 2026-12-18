"""Read-only comparison of a locally published wizard product over HTTP and MCP."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def verify(rest, mcp, expected=None):
    def decision(row):
        return {k: v for k, v in row.items() if k not in ("trace_id", "duration_ms")}

    if decision(rest) != decision(mcp):
        raise ValueError("REST and MCP disagree. Check the workspace, port and active version.")
    if rest.get("status") != "OK":
        raise ValueError("No verified count. Check the product, access and batch status.")
    value = rest.get("data", {}).get("vehicle_count")
    if type(value) is not int or value < 0:
        raise ValueError("Missing or invalid vehicle_count.")
    if expected is not None and expected != value:
        raise ValueError(f"Both clients agree, but expected {expected} and received {value}. "
                         "Check the active SQL version.")
    return value


async def query(home, port, expected):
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
    value = verify(rest, result, expected)
    print("PASS REST + MCP", rest["version"], "vehicle_count =", value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, nargs="?", default=Path("var/console"))
    parser.add_argument("port", type=int, nargs="?", default=8787)
    parser.add_argument("--expect", type=int, help="also verify the expected vehicle count")
    args = parser.parse_args()
    try:
        asyncio.run(asyncio.wait_for(query(args.workspace, args.port, args.expect), 30))
    except HTTPError as exc:
        parser.exit(1, f"HTTP {exc.code}. Check sandbox.volume activation and consumer access.\n")
    except (OSError, ExceptionGroup):
        parser.exit(1, "Check the running console, workspace, consumer key and port.\n")
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
