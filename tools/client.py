"""Standalone demo clients. Copy this file beside an installed datumpact-runtime."""
import argparse
import asyncio
import json
import os
import re
import secrets
import selectors
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

PRODUCT = "project.overdue_count"
CODES = {"OK": 200, "NOT_READY": 409, "CHECK_FAILED": 422, "FORBIDDEN": 403}


def http_body(code, row):
    if not isinstance(row, dict) or CODES.get(row.get("status")) != code:
        raise ValueError("unexpected HTTP response")
    return row


def unique(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return row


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


def decision(row, version):
    if (type(row) is not dict or row.get("product") != PRODUCT or type(version) is not str
            or not version or row.get("version") != version
            or row.get("status") not in CODES):
        raise ValueError("unknown decision or changed product")
    if row["status"] != "OK":
        if "data" in row:
            raise ValueError("unexpected data")
        return None
    data = row.get("data")
    if (type(data) is not dict or set(data) != {"overdue_count"}
            or type(data["overdue_count"]) is not int or data["overdue_count"] < 0):
        raise ValueError("invalid metric")
    return data["overdue_count"]


def total(values):
    return sum(values) if len(values) == 2 and all(type(v) is int and v >= 0 for v in values) else None


async def report(call):
    found = await call("search_products")
    if found["status"] != "OK":
        raise ValueError("discovery failed")
    item, = [p for p in found["products"] if p["product"] == PRODUCT]
    detail = await call("describe_product", product_id=item["product"])
    if (type(item["version"]) is not str or not item["version"]
            or detail["status"] != "OK" or detail["product"] != PRODUCT
            or detail["version"] != item["version"] or type(detail["description"]["limitations"]) is not str
            or set(detail["requestSchema"]["required"]) != {"day", "dept"}
            or set(detail["output"]) != {"overdue_count"} or not detail["description"]["limitations"]):
        raise ValueError("unexpected contract")
    print(json.dumps(dict(product=PRODUCT, version=item["version"], limitations=detail["description"]["limitations"]),
                     ensure_ascii=False))
    counts = []
    for dept in ("D06", "D04", "D03", "D01"):
        row = await call("query_product", product_id=PRODUCT, parameters={"day": "2026-12-16", "dept": dept})
        counts.append(decision(row, item["version"]))
        fields = ("product", "version", "status", "stage", "rule", "trace_id", "data")
        print(json.dumps({"dept": dept, **{key: row[key] for key in fields if key in row}}))
        if row["status"] == "FORBIDDEN":
            combined = None
            break
    else:
        combined = total(counts[:2])
    print(json.dumps({"D06 + D04": combined if combined is not None else "pending"}))


async def mcp():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server = StdioServerParameters(command=sys.executable, args=["-m", "dpr", "mcp", "--demo"])
    async with stdio_client(server) as streams, ClientSession(*streams) as client:
        await client.initialize()

        async def call(tool, **args):
            return mcp_body(await client.call_tool(tool, args))

        await report(call)


async def rest():
    token = secrets.token_urlsafe()
    command = [sys.executable, "-m", "dpr", "serve", "--demo", "--port", "0"]
    with subprocess.Popen(command, env=dict(os.environ, DPR_TOKEN=token),
                          stdout=subprocess.PIPE, text=True) as proc:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                if not selector.select(15):
                    raise TimeoutError("startup")
            origin = json.loads(proc.stdout.readline(), object_pairs_hook=unique)["url"]
            if not re.fullmatch(r"http://127[.]0[.]0[.]1:[0-9]{1,5}", origin):
                raise ValueError("Expected a local demo host")
            url = origin + "/v1/products"
            http = build_opener(ProxyHandler({}), NoRedirect())

            async def call(tool, product_id=None, parameters=None):
                path = url + ("/" + product_id if product_id else "")
                body = None
                if tool == "query_product":
                    path += "/query"
                    body = json.dumps(parameters).encode()
                req = Request(path, body, {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
                try:
                    response = http.open(req, timeout=8)
                except HTTPError as exc:
                    response = exc
                with response:
                    return http_body(response.status, json.load(response, object_pairs_hook=unique))

            await report(call)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("protocol", choices=("rest", "mcp"))
    args = parser.parse_args()
    try:
        asyncio.run(asyncio.wait_for(mcp() if args.protocol == "mcp" else rest(), 60))
    except Exception:
        sys.exit("Client or contract error. Stop and withhold the total.")
