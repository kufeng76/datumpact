"""Check the offline station report with synthetic responses only."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

REPORT = Path(__file__).resolve().parents[1] / "examples/report-total/report.py"
total = runpy.run_path(str(REPORT))["total"]


class ReportTotal(unittest.TestCase):
    def test_offline_report(self):
        with TemporaryDirectory() as folder:
            output = subprocess.check_output(
                [sys.executable, "-I", "-S", str(REPORT)], cwd=folder, text=True, timeout=5
            ).splitlines()
        self.assertIn("S001 + S002 = 3", output)
        self.assertIn("ZERO_A + ZERO_B = 0 (synthetic)", output)
        self.assertIn("S002 + S005 = unavailable (OK + NOT_READY)", output)
        self.assertIn("S005 + S002 = unavailable (NOT_READY + OK)", output)
        self.assertIn("S001 + S009 = unavailable (OK + FORBIDDEN)", output)

    def test_two_positive_counts(self):
        first = {"status": "OK", "data": {"vehicle_count": 7}}
        second = {"status": "OK", "data": {"vehicle_count": 5}}
        self.assertEqual(total(first, second), 12)

    def test_both_responses_must_confirm_a_count(self):
        good = {"status": "OK", "data": {"vehicle_count": 7}}
        # Invented malformed responses, including a denial with stray data.
        for bad in (
            None,
            {"status": "FORBIDDEN", "data": {"vehicle_count": 1}},
            {"status": "OK"},
            {"status": "OK", "data": {}},
            {"status": "OK", "data": {"vehicle_count": -1}},
            {"status": "OK", "data": {"vehicle_count": False}},
        ):
            with self.subTest(response=bad):
                self.assertIsNone(total(good, bad))
                self.assertIsNone(total(bad, good))
