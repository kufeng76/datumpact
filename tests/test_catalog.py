import json
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile, ZipInfo

from dpr.catalog import Catalog
from dpr.loader import PackageError
from tests.test_snapshot import FOLDER


def candidate(root, version="1.0.0", source=FOLDER):
    folder = shutil.copytree(source, root / version)
    for path in folder.rglob("*.yaml"):
        text = path.read_text().replace("status: draft", "status: active")
        if path.name in ("product.odps.yaml", "runtime.yaml"):
            text = text.replace("version: 1.0.0", "version: " + version, 1)
        path.write_text(text)
    return folder


class CatalogTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "host"
        self.catalog = Catalog(self.home)

    def test_empty_and_restart(self):
        self.assertEqual(self.catalog.list(), [])
        meta = self.catalog.install(FOLDER)
        self.assertEqual(meta["status"], "draft")
        self.assertEqual(len(meta["sha256"]), 64)
        self.assertEqual(Catalog(self.home).list(), [meta])
        self.assertEqual(self.catalog.active(), [])

    def test_immutable_even_when_input_changed(self):
        folder = candidate(self.root)
        meta = self.catalog.install(folder)
        query = folder / "query.sql"
        query.write_text(query.read_text() + "\n-- changed\n")
        with self.assertRaisesRegex(PackageError, "conflict"):
            self.catalog.install(folder)
        self.assertEqual(self.catalog.list(), [meta])

    def test_same_digest_for_zip_and_folder(self):
        folder = candidate(self.root)
        path = self.root / "one.zip"
        with ZipFile(path, "w") as archive:
            for f in folder.rglob("*"):
                archive.write(f, f.relative_to(folder))
        self.assertEqual(self.catalog.install(folder), self.catalog.install(path))

    def test_unsafe_archive_members(self):
        for member in ["../x", "/etc/x", "C:/file", "nested/../file", "a\\file",
                       "link", "large", "RUNTIME.yaml"]:
            with self.subTest(member=member):
                path = self.root / "bad.zip"
                with ZipFile(path, "w") as archive:
                    for f in FOLDER.rglob("*"):
                        archive.write(f, f.relative_to(FOLDER))
                    info = ZipInfo(member)
                    if member == "link":
                        info.external_attr = 0o120777 << 16
                    archive.writestr(info, b"x" * (2**21 if member == "large" else 1))
                with self.assertRaises(PackageError):
                    self.catalog.install(path)
        self.assertEqual(self.catalog.list(), [])

    def test_unsafe_directory_and_mixed_status(self):
        folder = candidate(self.root)
        link = folder / "link"
        link.symlink_to(folder / "runtime.yaml")
        with self.assertRaises(PackageError):
            self.catalog.install(folder)
        link.unlink()
        shutil.copy(FOLDER / "contracts/source.odcs.yaml", folder / "contracts")
        with self.assertRaises(PackageError):
            self.catalog.install(folder)
        self.assertEqual(self.catalog.list(), [])

    def test_yaml_depth_is_bounded_even_for_descriptive_metadata(self):
        folder = candidate(self.root)
        path = folder / "product.odps.yaml"
        path.write_text(path.read_text().replace("tags: [交通运营, 收费站, 通行量]",
                                                "tags: " + "[" * 40 + "1" + "]" * 40))
        with self.assertRaisesRegex(PackageError, "depth"):
            self.catalog.install(folder)

    def test_request_patterns_must_be_bounded(self):
        folder = candidate(self.root)
        path = folder / "runtime.yaml"
        path.write_text(path.read_text().replace("^[A-Z][A-Z0-9_-]{0,31}$", "^(A+)+$"))
        with self.assertRaisesRegex(PackageError, "pattern"):
            self.catalog.install(folder)
