from pathlib import Path
import unittest

from dpr.builder import inspect_sql
from dpr.loader import PackageError

ORDERS = Path(__file__).resolve().parents[1] / "examples/wizard/orders"
SQL = (ORDERS / "v1.sql").read_text()
DDL = (ORDERS / "schema.sql").read_text()


class Preflight(unittest.TestCase):
    def test_diagnose_before_loading_rows(self):
        query = "-- UPPER(ignored)\n" + SQL.replace("status =", "UPPER(status) =")
        with self.assertRaisesRegex(PackageError, r"第 6 行.*UPPER.*上游"):
            inspect_sql(query, DDL)
        with self.assertRaisesRegex(PackageError, "missing_field"):
            inspect_sql(SQL.replace("status =", "missing_field ="), DDL)

    def test_preflight_matches_scoped_query_rules(self):
        for suffix in [" OR 1=1", " AND refunded > :third", " AND status =", "; DELETE FROM orders"]:
            with self.subTest(suffix=suffix), self.assertRaises(PackageError):
                inspect_sql(SQL + suffix, DDL)
        with self.assertRaisesRegex(PackageError, "命名参数"):
            inspect_sql((ORDERS / "original.sql").read_text(), DDL)

    def test_literals_comments_and_renamed_parameters(self):
        query = SQL.replace(":order_date", ":day").replace(":store_id", ":site")
        query += " AND TRIM(status) != 'UPPER(status)' /* LOWER() */"
        table, _, column, day, scope = inspect_sql(query, DDL)
        self.assertEqual((table, column, day, scope),
                         ("orders", "order_count", ("order_date", "day"), ("store_id", "site")))

    def test_reject_oversized_inputs(self):
        with self.assertRaises(PackageError):
            inspect_sql(SQL + " " * 8192, DDL)


class Sandbox(unittest.TestCase):
    def test_remap_exact_scope_only_and_never_create_evidence(self):
        from dpr.sandbox import remap
        source = (ORDERS / "rows.csv").read_text().replace("S001", "BR021").replace("O001", "BR021")
        manifest = (ORDERS / "manifest.csv").read_text().replace("S001", "BR021")
        args = dict(sql=SQL, ddl=DDL, rows=source, manifest=manifest,
                    original="BR021", target="S002", profile="station")
        mapped = remap(**args)
        self.assertIn("S002,BR021,PAID", mapped["csv"])
        self.assertIn("S002,PUBLISHED,4", mapped["manifest"])
        self.assertEqual(remap(**(args | {"manifest": ""}))["manifest"], "")
        for change in [dict(original="X"), dict(target="S009"), dict(profile="project"),
                       dict(rows=source.replace("BR021", "S002", 1)),
                       dict(manifest=manifest.replace("BR021", "S002"))]:
            with self.assertRaises(PackageError):
                remap(**(args | change))

    def test_orders_starter_and_denied_scope(self):
        from dpr.sandbox import starter
        from dpr.builder import build
        form = starter("orders")
        self.assertFalse(form["confirmed"])
        self.assertEqual(build(form | dict(confirmed=True)).preview()["data"], {"order_count": 3})
        self.assertEqual(build(form | dict(confirmed=True, scope="BR021")).preview()["status"], "FORBIDDEN")


class Client(unittest.TestCase):
    def test_guard_identity_version_field_and_value(self):
        from tools.tour.query import verify
        row = dict(status="OK", product="orders.valid_count", version="1.0.0", data={"order_count": 0})
        expected = dict(product=row["product"], version="1.0.0", field="order_count")
        self.assertEqual(verify(row, row, 0, **expected), 0)
        for change in [dict(product="sandbox.volume"), dict(version="1.1.0"),
                       dict(data={"vehicle_count": 0}), dict(data={"order_count": False}),
                       dict(data={"order_count": 0, "more": 3})]:
            with self.assertRaises(ValueError):
                verify(row | change, row | change, **expected)

    def test_current_product_command_and_stale_expectations(self):
        import subprocess
        import sys
        from tools.tour.lifecycle import console, Demo, definition
        with console() as (home, url):
            host = Demo(home, url)
            spec = definition("1.0.0")
            proof = host.admin("preview", spec=spec)["proof"]
            host.admin("publish", spec=spec, proof=proof, reviewed=True)
            cmd = [sys.executable, "tools/tour/query.py", str(home), url.rsplit(":", 1)[1],
                   "--product", spec["name"], "--params", '{"store_id":"S001","order_date":"2026-12-16"}']
            for extra, code, marker in [([], 0, "order_count = 3"), (["--version", "1.1.0"], 1, "active 1.0.0"),
                                        (["--field", "vehicle_count"], 1, "field"),
                                        (["--expect", "2"], 1, "expected 2")]:
                proc = subprocess.run(cmd+extra, text=True, capture_output=True, timeout=30)
                self.assertEqual(proc.returncode, code, proc.stderr)
                self.assertIn(marker, proc.stdout + proc.stderr)
                self.assertNotIn(host.token, proc.stdout + proc.stderr)

    def test_console_interrupt_has_no_traceback(self):
        import json
        import os
        import signal
        from urllib.request import build_opener, ProxyHandler
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            home = Path(tmp) / "console"
            cmd = [sys.executable, "-m", "dpr", "console", "--no-open", "--port", "0", "--workspace", str(home)]
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=dict(os.environ, PYTHONPATH="src"), text=True) as server:
                try:
                    origin = json.loads(server.stdout.readline())["url"]
                    with build_opener(ProxyHandler({})).open(origin, timeout=10) as response:
                        self.assertEqual(response.status, 200)
                    server.send_signal(signal.SIGINT)
                    _, errors = server.communicate(timeout=10)
                finally:
                    if server.poll() is None:
                        server.kill()
                self.assertNotIn("Traceback", errors)
                self.assertFalse((home / "console.key").exists())
