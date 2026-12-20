"""Compare REST and MCP for a published product in the local console workspace."""
import argparse
import asyncio
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from dpr.contracts.decoding import unique
from dpr.contracts.resources import SOURCE_CHECKOUT


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected redirect from local host")


def mcp_body(reply):
    if reply.isError:
        raise ValueError("MCP tool failed")
    row = reply.structuredContent
    if row is None:
        if len(reply.content) != 1 or not isinstance(getattr(reply.content[0], "text", None), str):
            raise ValueError("Expected one MCP JSON result")
        row = json.loads(reply.content[0].text, object_pairs_hook=unique)
    if type(row) is not dict:
        raise ValueError("Invalid MCP result")
    return row


def verify(rest, mcp, expected=None, *, product=None, version=None, field="vehicle_count"):
    def decision(row):
        return {k: v for k, v in row.items() if k not in ("trace_id", "duration_ms")}

    if decision(rest) != decision(mcp):
        raise ValueError("REST and MCP disagree. Check the workspace, port and active version.")
    if rest.get("status") != "OK":
        raise ValueError("No verified count. Check the product, access and batch status.")
    if product is not None and rest.get("product") != product:
        raise ValueError("Unexpected product. Check --product and the workspace.")
    if version is not None and rest.get("version") != version:
        raise ValueError(f"Expected version {version}. Refresh the product after an upgrade or rollback.")
    for response in (rest, mcp):
        data = response.get("data")
        if type(data) is not dict or set(data) != {field} or type(data[field]) is not int or data[field] < 0:
            raise ValueError(f"Missing or invalid {field}.")
    value = rest["data"][field]
    if expected is not None and expected != value:
        raise ValueError(f"Both clients agree, but expected {expected} and received {value}. "
                         "Check the active SQL version.")
    return value


async def query(home, port, expected, product, params, version, field):
    token = (home / "consumer.key").read_text().strip()
    url = f"http://127.0.0.1:{port}/v1/products/{product}"
    http = build_opener(ProxyHandler({}), NoRedirect())

    def request(path, data=None):
        req = Request(url + path, data=data, headers={"Authorization": f"Bearer {token}",
                                                     "Content-Type": "application/json"})
        with http.open(req, timeout=10) as reply:
            if reply.status != 200:
                raise ValueError("Unexpected HTTP status")
            return json.load(reply, object_pairs_hook=unique)

    spec = request("")
    if spec.get("product") != product or spec.get("status") != "OK" or len(spec["output"]) != 1:
        raise ValueError("Unexpected product description.")
    if version and version != spec["version"]:
        raise ValueError(f"Expected version {version}, active {spec['version']}. Refresh the integration example.")
    if field and field not in spec["output"]:
        raise ValueError("Output field does not match the active contract.")
    field = next(iter(spec["output"]))
    if set(params) != set(spec["requestSchema"]["required"]):
        raise ValueError("Expected parameters: " + ", ".join(spec["requestSchema"]["required"]))
    print(product, json.dumps(params), flush=True)
    rest = request("/query", json.dumps(params).encode())
    env = {"DPR_TOKEN": token}
    args = ["-m", "dpr", "--home", str(home), "mcp"]
    if SOURCE_CHECKOUT:
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[2])
    else:
        args.insert(0, "-I")
    server = StdioServerParameters(command=sys.executable, args=args, env=env)
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()
        rpc = await session.call_tool("query_product", {"product_id": product, "parameters": params})
        result = mcp_body(rpc)
    value = verify(rest, result, expected, product=product, version=spec["version"], field=field)
    print("REST", 200, rest["status"], rest["data"])
    print("MCP query_product", result["status"], result["data"])
    print("PASS REST + MCP", rest["version"], field, "=", value)


def parameters(text):
    value = json.loads(text, object_pairs_hook=unique)
    if type(value) is not dict or len(value) != 2 or any(type(v) is not str for v in value.values()):
        raise ValueError("Expected two named string parameters")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, nargs="?", default=Path("var/console"))
    parser.add_argument("port", type=int, nargs="?", default=8787)
    parser.add_argument("--product", help="published product ID, used with --params")
    parser.add_argument("--params", type=parameters, help="JSON object with day and scope")
    parser.add_argument("--version", help="require this active product version")
    parser.add_argument("--field", help="require this output field")
    parser.add_argument("--expect", type=int, help="also verify the expected metric value")
    args = parser.parse_args()
    if (args.product is None) != (args.params is None):
        parser.error("Specify both --product and --params. Without both the default is sandbox.volume.")
    product = "sandbox.volume" if args.product is None else args.product
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,30}\.[a-z][a-z0-9_]{0,48}", product) or not 1 <= args.port <= 65535:
        parser.error("Invalid product ID or port")
    params = args.params or {"pass_date": "2026-12-16", "station_id": "S001"}
    try:
        task = query(args.workspace, args.port, args.expect, product, params, args.version, args.field)
        asyncio.run(asyncio.wait_for(task, 30))
    except HTTPError as exc:
        try:
            status = json.load(exc)["status"]
        except (ValueError, KeyError, TypeError):
            status = "unavailable"
        parser.exit(1, f"HTTP {exc.code} {status}. Check {product} activation, parameters and access. "
                       "For another product use --product and --params.\n")
    except (OSError, ExceptionGroup, KeyError, TypeError):
        parser.exit(1, "Check the running console, workspace, consumer key and port.\n")
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
