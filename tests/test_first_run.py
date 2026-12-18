import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from tools.tour import query

ROOT = Path(__file__).resolve().parents[1]


class FirstRun(unittest.TestCase):
    def run_demo(self, *args):
        return subprocess.check_output([sys.executable, "-m", "dpr", "demo", *args],
                                       cwd=ROOT, env=dict(os.environ, PYTHONPATH="src"), text=True)

    def test_table_and_json(self):
        output = self.run_demo("--format", "table")
        for scope, status, value in [("D01", "OK", "2"), ("D06", "OK", "0"),
                                     ("D04", "NOT_READY", "-"), ("D03", "CHECK_FAILED", "-"),
                                     ("S001", "OK", "3"), ("S009", "FORBIDDEN", "-")]:
            row = next(line for line in output.splitlines() if line.startswith(scope))
            self.assertEqual(row.split()[:3], [scope, status, value])
        self.assertEqual(len([json.loads(line) for line in self.run_demo("--format", "json").splitlines()]), 6)

    def test_raw_counts_are_separate_from_verified_results(self):
        output = subprocess.check_output([sys.executable, "tools/tour/compare.py"], cwd=ROOT, text=True)
        rows = [line.split() for line in output.splitlines() if line.startswith("D0")]
        self.assertEqual(rows, [
            ["D01", "5", "5", "2", "OK", "2"], ["D02", "1", "1", "0", "OK", "0"],
            ["D06", "0", "0", "0", "OK", "0"], ["D04", "-", "0", "0", "NOT_READY", "-"],
            ["D03", "2", "1", "1", "CHECK_FAILED", "-"]])

    def test_protocol_parity_and_business_expectation(self):
        row = dict(status="OK", version="1.1.0", data=dict(vehicle_count=2))
        other = dict(row, duration_ms=2, trace_id="other")
        self.assertEqual(query.verify(row, other), 2)
        self.assertEqual(query.verify(row, other, 2), 2)
        with self.assertRaisesRegex(ValueError, "expected 3.*received 2"):
            query.verify(row, other, 3)
        for changed in [dict(version="1.0.0"), dict(data=dict(vehicle_count=3)), dict(status="NOT_READY")]:
            with self.assertRaises(ValueError):
                query.verify(row, {**other, **changed})
        with self.assertRaises(ValueError):
            query.verify(dict(status="FORBIDDEN"), dict(status="FORBIDDEN"))

    def test_bilingual_preview_entry_points(self):
        import tomllib
        version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
        for suffix in ("", ".zh-CN"):
            readme = (ROOT / f"README{suffix}.md").read_text()
            intro = readme.split("\n## ", 1)[0]
            for link in (f"docs/quickstart{suffix}.md", "CONTRIBUTING.md", "github.io/datumpact/"):
                self.assertIn(link, intro)
            for text in ("v" + version, "COUNT(*)", "D06", "NOT_READY", "CHECK_FAILED", "3 → 2 → 3",
                         "datumpact-runtime demo", "python -m dpr"):
                self.assertIn(text, readme, text)
            for doc in ("quickstart", "commands"):
                guide = (ROOT / f"docs/{doc}{suffix}.md").read_text()
                self.assertIn(f"datumpact_runtime-{version}-py3-none-any.whl", guide, doc)
                self.assertIn("datumpact-runtime console", guide, doc)

    def test_both_clients_must_return_integers_even_for_zero(self):
        valid = dict(status="OK", data={"vehicle_count": 0})
        for value in (False, 0.0):
            invalid = dict(status="OK", data={"vehicle_count": value})
            for pair in ((valid, invalid), (invalid, valid)):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    query.verify(*pair)
