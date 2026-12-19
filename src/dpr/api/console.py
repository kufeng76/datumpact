"""Serve the local studio and the existing consumer REST API on loopback only."""
import fcntl
import json
from pathlib import Path
import secrets
import socket
import sqlite3
import webbrowser

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Mount, Route
import uvicorn

from dpr.contracts import PackageError
from dpr.contracts.decoding import unique
from dpr.studio.team import AccessDenied
from dpr.studio import Workspace
from dpr.studio.workspace import write_private
from .rest import application as rest

ASSETS = Path(__file__).resolve().parents[1] / "web"


def application(workspace, key, origin):
    async def endpoint(request):
        supplied = request.headers.get("x-dpr-console", "")
        if (request.headers.getlist("origin") != [origin] or len(request.headers.getlist("x-dpr-console")) != 1
                or not supplied.isascii() or not supplied):
            return JSONResponse(dict(error="控制台会话无效，请从本机重新打开。"), 403)
        try:
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                raise ValueError
            data = bytearray()
            async for chunk in request.stream():
                if len(data) + len(chunk) > 1200000:
                    return JSONResponse(dict(error="表单超过 1.2 MB"), 413)
                data.extend(chunk)
            body = json.loads(data, object_pairs_hook=unique)
            if type(body) is not dict:
                raise ValueError
            result = await run_in_threadpool(workspace.team.request, supplied, key,
                                             request.path_params["action"], body)
            if isinstance(result, bytes):
                return Response(result, media_type="application/zip",
                                headers={"Content-Disposition": "attachment; filename=draft.zip"})
            return JSONResponse(result)
        except AccessDenied:
            return JSONResponse(dict(error="密钥失效或无权执行此操作，请重新登录。"), 403)
        except PackageError as exc:
            return JSONResponse(dict(error=str(exc)[:220]), 400)
        except (ValueError, TypeError, KeyError, RecursionError, OSError, sqlite3.Error, OverflowError):
            return JSONResponse(dict(error="请求或本地配置无效，请检查输入。"), 400)

    async def static(request):
        return FileResponse(ASSETS / (request.url.path.lstrip("/") or "index.html"))

    app = Starlette(routes=[Route("/console/{action}", endpoint, methods=["POST"]),
                            *(Route(url, static) for url in ("/", "/app.js", "/i18n.js", "/studio.js", "/review.js", "/monitor.js", "/team.js", "/style.css", "/layers.svg")),
                            Mount("/", app=rest(workspace.service))])

    async def local_only(request, call_next):
        if request.headers.getlist("host") != [origin.removeprefix("http://")]:
            return Response(status_code=403)
        response = await call_next(request)
        response.headers.update({"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                                 "X-Content-Type-Options": "nosniff",
                                 "Content-Security-Policy": "default-src 'self'; object-src 'none'; "
                                 "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"})
        return response

    app.add_middleware(BaseHTTPMiddleware, dispatch=local_only)
    return app


def serve(folder, port, auto_open):
    workspace = Workspace(folder)
    with (workspace.home / "console.lock").open("a") as lock, socket.socket() as sock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        sock.bind(("127.0.0.1", port))
        sock.listen()
        origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
        key = secrets.token_urlsafe(32)
        path = workspace.home / "console.key"
        write_private(path, key)
        app = application(workspace, key, origin)
        config = uvicorn.Config(app, access_log=False, log_level="critical", proxy_headers=False,
                                lifespan="off", ws="none")
        print(json.dumps({"url": origin, "key_file": str(path)}), flush=True)
        try:
            if auto_open:
                webbrowser.open(origin + "/#" + key)
            uvicorn.Server(config).run(sockets=[sock])
        except KeyboardInterrupt:
            pass  # normal interactive shutdown
        finally:
            path.unlink(missing_ok=True)
