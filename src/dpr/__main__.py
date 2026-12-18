"""Validate, demonstrate, administer or serve local DatumPact products."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from .artifacts import capture, digest, verify
from .catalog import Catalog
from .decoding import unique
from .demo import EXAMPLES_BY_NAME, demo, init_demo
from .events import Events
from .host import Host
from .loader import PackageError
from .service import identity


def arguments():
    parser = argparse.ArgumentParser(prog="dpr", description=__doc__)
    parser.add_argument("--home", type=Path, default=Path("var/dpr"))
    commands = parser.add_subparsers(required=True, dest="command")
    for command in ("validate", "import"):
        commands.add_parser(command, help="local product directory or ZIP").add_argument("folder", type=Path)
    trial = commands.add_parser("demo", help="run six scenarios or one built-in request")
    trial.add_argument("--format", choices=("table", "json"),
                       help="six scenarios only, default table in terminals and JSON when piped")
    trial.add_argument("product", nargs="?", choices=EXAMPLES_BY_NAME)
    trial.add_argument("--params", help="JSON request object for the named product")
    for command in ("init-demo", "list", "mcp"):
        commands.add_parser(command)
    for command in ("trial", "approve", "activate"):
        sub = commands.add_parser(command)
        sub.add_argument("sha256")
        if command == "trial":
            sub.add_argument("--params", required=True)
    for command in ("disable", "rollback"):
        commands.add_parser(command).add_argument("name")
    commands.add_parser("serve").add_argument("--port", type=int, default=8765)
    commands.add_parser("trace").add_argument("trace_id")
    console = commands.add_parser("console", help="local studio with an isolated demo workspace")
    console.add_argument("--workspace", type=Path, default=Path("var/console"))
    console.add_argument("--port", type=int, default=8787)
    console.add_argument("--no-open", action="store_true")
    return parser, parser.parse_args()


def params(raw):
    try:
        value = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError) as exc:
        raise PackageError("invalid JSON request") from exc
    if not isinstance(value, dict):
        raise PackageError("expected a JSON object")
    return value


def run(args):
    home, command = args.home, args.command
    if command == "console":
        from .console import serve
        serve(args.workspace, args.port, not args.no_open)
        return
    if command == "serve":
        from .rest import serve
        serve(home, args.port)
        return
    if command == "mcp":
        import asyncio
        from .mcp_server import serve
        asyncio.run(serve(home))
        return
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


if __name__ == "__main__":
    raise SystemExit(main())
