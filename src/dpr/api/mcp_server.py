"""MCP stdio for one host-bound identity. No credential fields in tool arguments."""
import asyncio
import json
import logging
import os

from jsonschema import Draft201909Validator
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from dpr.runtime import Service


def definition(name, description, fields):
    properties = {key: {"type": "object" if key == "parameters" else "string"} for key in fields}
    if "q" in properties:
        properties["q"]["description"] = (
            "Omit to list all visible products. Otherwise use one short literal substring of the product "
            "name or purpose, without dates, scope codes or a list of keywords.")
    return Tool(name=name, description=description, inputSchema={
        "type": "object", "properties": properties, "additionalProperties": False,
        "required": [k for k in fields if k != "q"]})


TOOLS = {
    "search": definition("search_products",
                         "Start with {} to list authorized products. Pass product as product_id to describe_product.",
                         ["q"]),
    "describe": definition("describe_product",
                           "Read purpose, limitations, requestSchema, output and lineage before querying.",
                           ["product_id"]),
    "health": definition("check_health", "Read the last scoped observation only. Never use it as a query result.",
                         ["product_id", "parameters"]),
    "query": definition("query_product",
                        "Use describe_product's requestSchema. Query each scope once. Only OK has data. "
                        "NOT_READY means unconfirmed, never zero. Do not retry immediately.",
                        ["product_id", "parameters"]),
}


async def serve(home, *, demo_token=None):
    logging.disable(logging.CRITICAL)
    server = Server("datumpact-runtime")
    service = Service(home)
    token = demo_token if demo_token is not None else os.environ.get("DPR_TOKEN", "")

    @server.list_tools()
    async def list_tools():
        return list(TOOLS.values())

    @server.call_tool(validate_input=False)
    async def invoke(name, arguments):
        # Return a bounded validation error without echoing rejected arguments.
        result = {"status": "INVALID_ARGUMENT"}
        for operation, tool in TOOLS.items():
            if name == tool.name and Draft201909Validator(tool.inputSchema).is_valid(arguments):
                result = await asyncio.to_thread(service.call, token, operation,
                                                 arguments.get("product_id", ""),
                                                 arguments.get("parameters"), arguments.get("q", ""))
                break
        if demo_token is not None:
            result["mode"] = "Demo"
        return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False))], result

    async with stdio_server() as streams:
        await server.run(*streams, server.create_initialization_options())
