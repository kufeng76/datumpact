import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from dpr.catalog import Catalog
from dpr.host import Host
from dpr.loader import PackageError
from tests.test_catalog import candidate
from tests.test_snapshot import WHO, PARAMS, TODAY, FIXTURE, FOLDER

NAME = "traffic.station_daily_volume"


class LocalTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "host"
        self.catalog = Catalog(self.home)
        self.source = self.root / "events.sqlite"
        self.write(FIXTURE)
        self.config = {"demo_today": TODAY.isoformat(), "sources": {"traffic_readonly": {
            "path": str(self.source), "tables": ["station_manifest", "vehicle_pass"],
            "role": "station_reader", "grants": "effectiveStations", "product": NAME}},
            "identities": {}}
        self.configure()
        self.host = Host(self.home, TODAY)

    def configure(self):
        (self.home / "host.json").write_text(json.dumps(self.config))

    def write(self, sql):
        db = sqlite3.connect(self.source)
        try:
            db.executescript(sql)
        finally:
            db.close()

    def deploy(self, version="1.0.0"):
        meta = self.catalog.install(candidate(self.root, version))
        sha = meta["sha256"]
        self.assertEqual(self.host.trial(sha, PARAMS, WHO)["status"], "OK")
        self.host.approve(sha)
        self.host.activate(sha)
        return sha


class Deploy(LocalTest):
    def test_draft_trial_only(self):
        sha = self.catalog.install(FOLDER)["sha256"]
        self.assertEqual(self.host.trial(sha, PARAMS, WHO)["data"], {"vehicle_count": 3})
        with self.assertRaises(PackageError):
            self.host.approve(sha)
        with self.assertRaises(PackageError):
            self.host.activate(sha)
        self.assertEqual(self.catalog.active(), [])

    def test_failures_preserve_active_and_rollback_rechecks_binding(self):
        first = self.deploy()
        second = self.catalog.install(candidate(self.root, "2.0.0"))["sha256"]
        for command in (self.host.approve, self.host.activate):
            with self.assertRaises(PackageError):
                command(second)
        self.host.trial(second, PARAMS, WHO)
        with self.assertRaises(PackageError):
            self.host.activate(second)
        self.assertEqual(Host(self.home, TODAY).resolve(NAME).version, "1.0.0")
        self.host.approve(second)
        self.host.activate(second)
        self.assertEqual(self.host.resolve(NAME).version, "2.0.0")
        self.host.rollback(NAME)
        self.assertEqual(self.host.resolve(NAME).version, "1.0.0")
        self.host.disable(NAME)
        self.assertIsNone(Host(self.home).resolve(NAME))
        self.config["sources"]["traffic_readonly"]["tables"] = []
        self.configure()
        with self.assertRaises(PackageError):
            Host(self.home).activate(first)

    def test_failed_trial_and_tamper(self):
        self.deploy()
        sha = self.catalog.install(candidate(self.root, "2.0.0"))["sha256"]
        self.host.trial(sha, PARAMS, WHO)
        self.host.approve(sha)
        self.host.trial(sha, dict(PARAMS, station_id="S009"), WHO)
        with self.assertRaises(PackageError):
            self.host.activate(sha)
        with self.catalog.connect(True) as db:
            db.execute("UPDATE packages SET artifact=x'00' WHERE sha256=?", (sha,))
        with self.assertRaisesRegex(PackageError, "SHA-256"):
            self.host.activate(sha)
        self.assertEqual(self.host.resolve(NAME).version, "1.0.0")

    def test_missing_source_never_created_and_schema_drift_blocks_activation(self):
        sha = self.deploy()
        self.host.disable(NAME)
        self.write("DROP TABLE vehicle_pass;")
        with self.assertRaises(PackageError):
            self.host.activate(sha)
        self.source.rename(self.root / "gone")
        with self.assertRaises(PackageError):
            self.host.activate(sha)
        self.assertFalse(self.source.exists())

    def test_rollback_rejects_incompatible_output(self):
        self.deploy()
        folder = candidate(self.root, "2.0.0")
        for path in (folder / "query.sql", folder / "contracts/result.odcs.yaml"):
            path.write_text(path.read_text().replace("vehicle_count", "new_count"))
        sha = self.catalog.install(folder)["sha256"]
        self.host.trial(sha, PARAMS, WHO)
        self.host.approve(sha)
        self.host.activate(sha)
        with self.assertRaisesRegex(PackageError, "incompatible"):
            self.host.rollback(NAME)
        self.assertEqual(self.host.resolve(NAME).version, "2.0.0")

    def test_trial_uses_injected_host_date(self):
        sha = self.catalog.install(FOLDER)["sha256"]
        self.config["demo_today"] = "2026-12-16"
        self.configure()
        self.assertEqual(Host(self.home).trial(sha, PARAMS, WHO)["status"], "INVALID_ARGUMENT")
