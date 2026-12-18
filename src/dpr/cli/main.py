"""Validate, demonstrate, administer or serve local DatumPact products."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from dpr.contracts import PackageError
from dpr.contracts.artifacts import capture, digest, verify
from dpr.contracts.decoding import unique
from dpr.demo import EXAMPLES_BY_NAME, demo, init_demo
from dpr.runtime import Host
from dpr.runtime.catalog import Catalog
from dpr.runtime.events import Events
from dpr.runtime.service import identity


def arguments():
    parser = argparse.ArgumentParser(prog="dpr", description=__doc__)
    parser.add_argument("--home", type=Path, help="local host directory (default: var/dpr)")
    commands = parser.add_subparsers(required=True, dest="command")
    for command in ("validate", "import"):
        commands.add_parser(command, help="local product directory or ZIP").add_argument("folder", type=Path)
    trial = commands.add_parser("demo", help="run six scenarios or one built-in request")
    trial.add_argument("--format", choices=("table", "json"),
                       help="six scenarios only, default table in terminals and JSON when piped")
    trial.add_argument("product", nargs="?", choices=EXAMPLES_BY_NAME)
    trial.add_argument("--params", help="JSON request object for the named product")
    for command in ("init-demo", "list"):
        commands.add_parser(command)
    for command in ("trial", "approve", "activate"):
        sub = commands.add_parser(command)
        sub.add_argument("sha256")
        if command == "trial":
            sub.add_argument("--params", required=True)
    for command in ("disable", "rollback"):
        commands.add_parser(command).add_argument("name")
    http = commands.add_parser("serve", allow_abbrev=False)
    http.add_argument("--port", type=int, default=8765)
    for sub in (http, commands.add_parser("mcp", allow_abbrev=False)):
        sub.add_argument("--demo", action="store_true", help="use a temporary host with synthetic data only")
    commands.add_parser("trace").add_argument("trace_id")
    console = commands.add_parser("console", help="local studio with an isolated demo workspace")
    console.add_argument("--workspace", type=Path, default=Path("var/console"))
    console.add_argument("--port", type=int, default=8787)
    console.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    if getattr(args, "demo", False) and args.home is not None:
        parser.error("--demo cannot be combined with --home")
    if args.home is None:
        args.home = Path("var/dpr")
    return parser, args


def params(raw):
    try:
        value = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError) as exc:
        raise PackageError("invalid JSON request") from exc
    if not isinstance(value, dict):
        raise PackageError("expected a JSON object")
    return value


def serve_consumer(args):
    def start(home, demo_token=None):
        if args.command == "serve":
            from dpr.api.rest import serve
            serve(home, args.port, demo=demo_token is not None)
        else:
            import asyncio
            from dpr.api.mcp_server import serve
            asyncio.run(serve(home, demo_token=demo_token))

    if not getattr(args, "demo", False):
        return start(args.home)

    import secrets
    import signal
    from tempfile import TemporaryDirectory

    from dpr.demo import deploy_demo

    # Unwind the temporary directory on client termination as well as stdin EOF.
    previous = signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        with TemporaryDirectory(prefix="datumpact-") as folder:
            home = Path(folder) / "demo"
            token = secrets.token_urlsafe() if args.command == "mcp" else os.environ.get("DPR_TOKEN", "")
            deploy_demo(home, token)
            start(home, token)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, previous)


def run(args):
    home, command = args.home, args.command
    if command == "console":
        from dpr.api.console import serve
        serve(args.workspace, args.port, not args.no_open)
        return
    if command in ("serve", "mcp"):
        return serve_consumer(args)
    if command == "validate":
        blob = capture(args.folder)
        plan = verify(blob, digest(blob))
        return dict(status="VALID", product=plan.name, version=plan.version, sha256=digest(blob))
    if command == "demo":
        if args.product is not None or args.params is not None:
            if args.format == "table":
                raise PackageError("table format requires the six-scenario demo")
            if not args.product or args.params is None:
                raise PackageError("provide both product and --params")
            return next(demo(args.product, params(args.params)))
        table = args.format == "table" or (args.format is None and sys.stdout.isatty())
        for product in EXAMPLES_BY_NAME:
            if table:
                print(f"\n{product}   /   Demo   /   2026-12-16")
                print("Scope   Status          Count   Evidence")
            for result in demo(product):
                if table:
                    value = next(iter(result["data"].values())) if result["status"] == "OK" else "-"
                    reason = result.get("rule", result["stage"])
                    print(f"{result['scenario']:<8}{result['status']:<16}{value!s:<8}{reason}")
                else:
                    print(json.dumps(result))
        return
    if command == "init-demo":
        return init_demo(home, os.environ.get("DPR_TOKEN", ""))
    if command == "trace":
        return Events(home).trace(args.trace_id)
    if command == "import":
        return Catalog(home).install(args.folder)
    if command == "list":
        return Catalog(home).list()
    host = Host(home)
    if command == "trial":
        who = identity(host, os.environ.get("DPR_TOKEN", ""))
        return host.trial(args.sha256, params(args.params), who)
    if command in ("approve", "activate"):
        getattr(host, command)(args.sha256)
    else:
        getattr(host, command)(args.name)
    return dict(status="OK", action=command)


def main():
    parser, args = arguments()
    try:
        result = run(args)
        if result is not None:
            print(json.dumps(result))
            if args.command in ("demo", "trial") and result["status"] != "OK":
                return 1
        return 0
    except PackageError as exc:
        parser.error(str(exc))
    except (OSError, sqlite3.Error, ValueError, OverflowError, KeyError, TypeError):
        parser.error("invalid or unavailable local state, configuration or input")
