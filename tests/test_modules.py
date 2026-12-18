"""Regression checks for package boundaries and the legacy Python API."""
import ast
from contextlib import closing, nullcontext
from importlib import import_module
from importlib.util import resolve_name
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
import unittest

DPR = Path(__file__).resolve().parents[1] / "src/dpr"


class Modules(unittest.TestCase):
    def test_legacy_imports_share_implementations(self):
        pairs = [
            ("loader", "contracts", "compile_package compile_draft Plan Rule PackageError"),
            ("artifacts", "contracts.artifacts", "capture verify"),
            ("executor", "runtime", "execute"),
            ("host", "runtime", "Host"),
            ("service", "runtime", "Service"),
            ("sqlite", "connectors.sqlite", "snapshot read"),
            ("remote", "connectors.mysql", "MySQL mysql_sql"),
            ("doris", "connectors.doris", "Doris"),
            ("assistant", "assistant.intent", "FIELD INTENT GUIDE VALIDATOR offline predicate record"),
            ("builder", "authoring.builder", "Product propose build"),
            ("console", "studio.workspace", "Workspace write_private"),
            ("workspace", "studio", "Workspace"),
            ("rest", "api.rest", "application"),
            ("console", "api.console", "application"),
            ("mcp_server", "api.mcp_server", "serve"),
            ("__main__", "cli.main", "main params"),
        ]
        for old, new, names in pairs:
            with self.subTest(old=old, new=new):
                for name in names.split():
                    self.assertIs(getattr(import_module("dpr." + old), name),
                                  getattr(import_module("dpr." + new), name))

    def test_dependency_direction(self):
        allowed = {
            "contracts": set(),
            "connectors": {"contracts"},
            "runtime": {"contracts", "connectors"},
            "demo": {"contracts", "runtime"},
            "authoring": {"contracts", "runtime", "demo"},
            "assistant": {"contracts", "authoring"},
            "studio": {"contracts", "runtime", "demo", "authoring", "assistant"},
            "api": {"contracts", "runtime", "studio"},
            "cli": {"contracts", "runtime", "demo", "api"},
        }
        for layer, deps in allowed.items():
            files = [DPR / "demo.py"] if layer == "demo" else list((DPR / layer).rglob("*.py"))
            self.assertTrue(files, layer)
            for file in files:
                package = ".".join(("dpr", *file.parent.relative_to(DPR).parts))
                for node in ast.walk(ast.parse(file.read_text())):
                    if isinstance(node, ast.ImportFrom):
                        base = resolve_name("." * node.level + (node.module or ""), package)
                        modules = [base + "." + name.name for name in node.names]
                    elif isinstance(node, ast.Import):
                        modules = [name.name for name in node.names]
                    else:
                        continue
                    for module in modules:
                        if module.startswith("dpr."):
                            self.assertIn(module.split(".")[1], deps | {layer}, (file, module))
                            if layer == "runtime" and module.startswith("dpr.connectors."):
                                self.assertIn(module, {"dpr.connectors.open_reader",
                                                       "dpr.connectors.validate_binding",
                                                       "dpr.connectors.acquire"})

    def test_core_imports_without_ui_or_optional_drivers(self):
        with TemporaryDirectory() as temp:
            subprocess.run([sys.executable, "-c", """
import sys
from dpr.runtime import execute, Host, Service
from dpr.acceptance import build
from dpr.contracts import compile_draft
from pathlib import Path
compile_draft(Path(sys.argv[1]))
for module in ('dpr.api', 'dpr.cli', 'dpr.studio', 'dpr.assistant', 'dpr.authoring',
               'dpr.demo', 'starlette', 'uvicorn', 'mcp', 'pymysql'):
    assert module not in sys.modules, module
""", str(DPR.parents[1] / "examples/project-overdue")], cwd=temp, check=True,
                           env=dict(os.environ, PYTHONPATH=str(DPR.parent)))

    def test_consumer_transports_do_not_load_the_admin_workspace(self):
        subprocess.run([sys.executable, "-c", """
import sys
from dpr.api import rest, mcp_server
from dpr.runtime import Service
assert rest.Service is Service and mcp_server.Service is Service
for module in ('dpr.api.console', 'dpr.studio', 'dpr.assistant', 'dpr.demo', 'pymysql'):
    assert module not in sys.modules, module
"""], check=True, env=dict(os.environ, PYTHONPATH=str(DPR.parent)))

    def test_unknown_driver_never_falls_back_to_sqlite(self):
        from dpr.connectors import validate_binding
        from dpr.contracts import PackageError

        for driver in (None, "unknown", "sqlite"):
            with self.subTest(driver=driver), self.assertRaises(PackageError):
                validate_binding(None, {"driver": driver, "path": "/tmp/unapproved"})

    def test_reader_rolls_back_on_error_and_keeps_host_connection(self):
        from dpr.connectors import open_reader
        from dpr.contracts import compile_draft

        plan = compile_draft(DPR.parents[1] / "examples/project-overdue")
        deadline = monotonic() + 2
        with closing(sqlite3.connect(":memory:")) as db:
            with self.assertRaises(OSError):
                with open_reader(plan, lambda _: nullcontext(db), deadline) as reader:
                    self.assertTrue(db.in_transaction)
                    reader.read("SELECT * FROM sqlite_master", {}, deadline)
            self.assertFalse(db.in_transaction)
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (0,))
            self.assertEqual(db.execute("SELECT 1").fetchone(), (1,))
