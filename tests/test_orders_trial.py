import os
from pathlib import Path
import subprocess
import sys
import unittest

from dpr.builder import build

ROOT = Path(__file__).resolve().parents[1]


class OrderTrial(unittest.TestCase):
    def test_orders_and_independent_manifest(self):
        from tools.tour.lifecycle import definition
        for version, count in [("1.0.0", 3), ("1.1.0", 2)]:
            spec = definition(version)
            self.assertEqual(build(spec).preview()["data"], {"order_count": count})
            for manifest, expected in [("", "NOT_READY"), (spec["manifest"].replace(",4", ",3"), "CHECK_FAILED")]:
                result = build({**spec, "manifest": manifest}).preview()
                self.assertEqual(result["status"], expected)
                self.assertNotIn("data", result)

    def test_two_real_clients_through_activation_and_rollback(self):
        proc = subprocess.run([sys.executable, "tools/tour/lifecycle.py"], cwd=ROOT, text=True,
                              stdout=subprocess.PIPE, env=dict(os.environ, DPR_TOKEN="unused"), timeout=60)
        self.assertEqual(proc.returncode, 0)
        for client in ("REST", "MCP", "Console"):
            actual = [line.split()[1:4] for line in proc.stdout.splitlines() if line.startswith(client+" ")]
            self.assertEqual(actual, [["1.0.0", "OK", "3"], ["1.1.0", "OK", "2"], ["1.0.0", "OK", "3"]])
        self.assertNotIn("unused", proc.stdout)
        self.assertNotIn("consumer.key", proc.stdout)
