import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tests.portability import generate

ROOT = Path(__file__).resolve().parents[1]


class CLI(unittest.TestCase):
    def invoke(self, *args, code=0, cwd=ROOT):
        proc = subprocess.run([sys.executable, "-m", "dpr", *args], cwd=cwd,
                              env=dict(os.environ, PYTHONPATH=str(ROOT / "src")),
                              capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        self.assertNotIn("Traceback", proc.stderr)
        return proc

    def test_six_scenarios(self):
        lines = self.invoke("demo").stdout.splitlines()
        self.assertEqual(len(lines), 6)
        rows = [json.loads(line) for line in lines]
        self.assertEqual(len({row["trace_id"] for row in rows}), 6)
        by_scope = {row["scenario"]: row for row in rows}
        for key, status, data in [
            ("D01", "OK", {"overdue_count": 2}), ("D06", "OK", {"overdue_count": 0}),
            ("D04", "NOT_READY", None), ("D03", "CHECK_FAILED", None),
            ("S001", "OK", {"vehicle_count": 3}), ("S009", "FORBIDDEN", None),
        ]:
            row = by_scope[key]
            self.assertEqual(row["mode"], "Demo")
            self.assertEqual(row["status"], status)
            self.assertEqual(row.get("data"), data)
            self.assertEqual("data" in row, data is not None)
        self.assertEqual(by_scope["D03"]["rule"], "reconcile")

    def test_single_requests(self):
        for name, params, data in [
            ("project.overdue_count", dict(day="2026-12-16", dept="D02"), {"overdue_count": 0}),
            ("traffic.station_daily_volume", dict(pass_date="2026-12-16", station_id="S001"), {"vehicle_count": 3}),
        ]:
            row = json.loads(self.invoke("demo", name, "--params", json.dumps(params)).stdout)
            self.assertEqual(row["data"], data)
            self.assertEqual(row["product"], name)
        for params, status in [
            (dict(day="2026-12-16", dept="D04"), "NOT_READY"),
            (dict(day="2026-12-16", dept="D01", principal="my-secret"), "INVALID_ARGUMENT")
        ]:
            proc = self.invoke("demo", "project.overdue_count", "--params", json.dumps(params), code=1)
            self.assertNotIn("my-secret", proc.stdout + proc.stderr)
            result = json.loads(proc.stdout)
            self.assertEqual(result["status"], status)
            self.assertNotIn("data", result)

    def test_validate_only_and_reject_external_demo(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "draft"
            generate(folder)
            (folder / "tests").mkdir()
            (folder / "tests/fixture.sql").write_text("invalid fixture")
            self.assertIn("inventory.daily_receipts", self.invoke("validate", folder, cwd=work).stdout)
            self.invoke("demo", str(folder), "--params", "{}", code=2, cwd=work)
            (folder / "query.sql").write_text("DELETE FROM receipts")
            failure = self.invoke("validate", folder, code=2)
            self.assertIn("query.sql", failure.stderr)
            self.assertIn("statement", failure.stderr)

    def test_invalid_cli_usage(self):
        for args in [("demo", "project.overdue_count"), ("demo", "--params", "{}"),
                     ("demo", "project.overdue_count", "--params", "{secret")]:
            proc = self.invoke(*args, code=2)
            self.assertNotIn("secret", proc.stderr)
