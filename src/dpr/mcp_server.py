"""MCP stdio for one host-bound identity. No credential fields in tool arguments."""
import asyncio
import json
import logging
import os

from jsonschema import Draft201909Validator
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from .service import Service


def definition(name, description, fields):
    properties = {key: {"type": "object" if key == "parameters" else "string"} for key in fields}
    return Tool(name=name, description=description, inputSchema={
        "type": "object", "properties": properties, "additionalProperties": False,
        "required": [k for k in fields if k != "q"]})


TOOLS = {
    "search": definition("search_products", "Search authorized active products.", ["q"]),
    "describe": definition("describe_product", "Read semantics, parameters, output and lineage.", ["product_id"]),
    "health": definition("check_health", "Read the last scoped observation without querying the source.",
                         ["product_id", "parameters"]),
    "query": definition("query_product", "Run all checks and return a metric only on OK.",
                        ["product_id", "parameters"]),
}


async def serve(home):
    logging.disable(logging.CRITICAL)
    server = Server("datumpact-runtime")
    service = Service(home)
    token = os.environ.get("DPR_TOKEN", "")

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
        return [TextContent(type="text", text=json.dumps(result))]

    async with stdio_server() as streams:
        await server.run(*streams, server.create_initialization_options())
