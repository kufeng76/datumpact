"""Repository invariants for the development baseline."""
from hashlib import sha256
from pathlib import Path
import tomllib
import unittest

import yaml

from tests.portability import exercise_variant
from tools.check import ROOT, load, reference


class Baseline(unittest.TestCase):
    def test_locked_project_identity(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
        packages = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
        local, = [p for p in packages if p["source"].get("virtual") == "." or
                  p["source"].get("editable") == "."]
        self.assertEqual((local["name"], local["version"]),
                         ("datumpact-runtime", project["version"]))
        self.assertEqual(project["name"], local["name"])

    def test_schema_provenance(self):
        expected = {
            "odps.json": "b7eae1af15b3c6b18e5dffaa2119212acb38ec73286933c76d16c8712e0d90d1",
            "odcs.json": "edb41f33ec46e84780e99872ab2bd67f074959d2bf3e9c9fc54e61f8982b0d93",
        }
        for file, digest in expected.items():
            self.assertEqual(sha256((ROOT / "schemas" / file).read_bytes()).hexdigest(), digest)
            license_file = ROOT / "schemas" / (Path(file).stem.upper() + "-LICENSE")
            self.assertIn("Apache License", license_file.read_text())

    def test_fixture_coverage(self):
        for name, count in (("project-overdue", 15), ("station-volume", 9)):
            folder = ROOT / "examples" / name
            cases = load(folder / "tests/cases.yaml")
            self.assertEqual(len(cases), count)
            self.assertEqual(len({case["name"] for case in cases}), count)
            self.assertTrue({"OK", "CHECK_FAILED", "FORBIDDEN", "NOT_READY"} <=
                            {case["status"] for case in cases})
            self.assertTrue(any(c.get("count") == 0 and c["status"] == "OK" for c in cases))
            self.assertEqual(load(folder / "product.odps.yaml")["status"], "draft")

    def test_new_product_without_engine_changes(self):
        exercise_variant(reference)

    def test_pull_requests_are_read_only(self):
        workflow = yaml.load((ROOT / ".github/workflows/ci.yml").read_text(), Loader=yaml.BaseLoader)
        self.assertIn("pull_request", workflow["on"])
        self.assertNotIn("pull_request_target", workflow["on"])
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        steps = workflow["jobs"]["checks"]["steps"]
        self.assertTrue(any("tools/ci.py" in step.get("run", "") for step in steps))
        for step in steps:
            if "uses" in step:
                self.assertRegex(step["uses"], r"@[0-9a-f]{40}$")
