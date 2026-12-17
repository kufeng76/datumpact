from pathlib import Path
import shlex
import unittest

import yaml


class Gate(unittest.TestCase):
    def test_workflow_always_requires_runtime(self):
        path = Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"
        steps = yaml.safe_load(path.read_text())["jobs"]["checks"]["steps"]
        commands = [shlex.split(step.get("run", "")) for step in steps]
        self.assertTrue(any(cmd[-2:] == ["tools/ci.py", "--m1"] for cmd in commands))
