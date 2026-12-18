"""Public project identity stays distinct from the runtime distribution."""
from pathlib import Path
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Brand(unittest.TestCase):
    def test_project_and_runtime_names(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
        self.assertEqual(project["name"], "datumpact-runtime")
        self.assertEqual(project["urls"]["Repository"], "https://github.com/kufeng76/datumpact")
        for file, heading in (("README.md", "# DatumPact · 数契"),
                              ("README.zh-CN.md", "# 数契 · DatumPact")):
            with self.subTest(file=file):
                readme = (ROOT / file).read_text()
                self.assertEqual(readme.splitlines()[0], heading)
                self.assertIn(project["urls"]["Repository"], readme)
                self.assertIn("DatumPact Runtime", readme)
                self.assertIn("DatumPact Studio", readme)
                self.assertIn("python -m dpr", readme)

    def test_console_uses_platform_brand(self):
        html = (ROOT / "src/dpr/web/index.html").read_text()
        self.assertIn("<title>数契 · DatumPact</title>", html)
