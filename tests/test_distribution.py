"""Source and release metadata must describe the same runnable preview."""
from pathlib import Path
import tomllib
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dpr.contracts import loader, PackageError

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]


class Distribution(unittest.TestCase):
    def test_entry_point(self):
        self.assertEqual(PROJECT.get("scripts", {}).get("datumpact-runtime"), "dpr.cli.main:main")

    def test_preview_version(self):
        self.assertEqual(PROJECT["version"], "0.2.0a1")
        self.assertIn(f'v{PROJECT["version"]}</code>', (ROOT / "src/dpr/web/index.html").read_text())

    def test_modified_standard_is_rejected_before_validation(self):
        self.addCleanup(loader.standard.cache_clear)
        with TemporaryDirectory() as temp, patch.object(loader, "SCHEMAS", Path(temp)):
            (Path(temp) / "odps.json").write_text("{}")
            loader.standard.cache_clear()
            with self.assertRaisesRegex(PackageError, "odps"):
                loader.standard("odps")

    def test_preview_has_release_notes_and_artifact_check(self):
        self.assertIn(f'## {PROJECT["version"]} ', (ROOT / "CHANGELOG.md").read_text())
        workflow = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertIn("uv build --wheel", workflow)
        self.assertIn("python tools/check_distribution.py", workflow)
