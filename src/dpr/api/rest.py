"""Loopback-only HTTP consumer interface. Suppress access logs including query strings."""
import json
import socket

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from starlette.routing import Route
import uvicorn

from dpr.contracts import ERRORS
from dpr.contracts.decoding import unique
from dpr.runtime import Service

CODES = ERRORS | {"OK": 200, "NOT_FOUND": 404}


def application(service, *, demo=False):
    async def endpoint(request, operation):
        credentials = request.headers.getlist("authorization")
        token = ""
        if len(credentials) == 1 and credentials[0].startswith("Bearer "):
            token = credentials[0][7:]
        try:
            params = unique(request.query_params.multi_items())
            q = ""
            if operation == "query":
                if params or request.headers.get("content-type", "").split(";")[0] != "application/json":
                    raise ValueError
                body = bytearray()
                async for chunk in request.stream():
                    if len(body) + len(chunk) > 16384:
                        raise ValueError
                    body.extend(chunk)
                params = json.loads(body, object_pairs_hook=unique)
            elif operation == "search":
                q = params.pop("q", "")
                if params:
                    raise ValueError
            elif operation == "describe" and params:
                raise ValueError
            result = await run_in_threadpool(service.call, token, operation,
                                             request.path_params.get("name", ""), params, q)
        except (ValueError, RecursionError):
            result = {"status": "INVALID_ARGUMENT"}
        if demo:
            result["mode"] = "Demo"
        return JSONResponse(result, status_code=CODES[result["status"]], headers={"Cache-Control": "no-store"})

    def route(suffix, operation):
        async def handler(request):
            return await endpoint(request, operation)
        return Route("/v1/products" + suffix, handler, methods=["POST" if operation == "query" else "GET"])

    return Starlette(routes=[route("", "search"), route("/{name}", "describe"),
                             route("/{name}/health", "health"), route("/{name}/query", "query")])


def serve(home, port, *, demo=False):
    app = application(Service(home), demo=demo)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", port))
        sock.listen()
        config = uvicorn.Config(app, access_log=False, log_level="critical", proxy_headers=False,
                                lifespan="off", ws="none")
        print(json.dumps({"url": f"http://127.0.0.1:{sock.getsockname()[1]}"}), flush=True)
        uvicorn.Server(config).run(sockets=[sock])
