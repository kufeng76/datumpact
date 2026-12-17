from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic
import unittest

from dpr.loader import compile_draft
from dpr.policy import authorize, business_today
from dpr.sqlite import snapshot

FOLDER = Path(__file__).resolve().parents[1] / "examples/station-volume"
FIXTURE = (FOLDER / "tests/fixture.sql").read_text()
WHO = dict(id="local", roles=["station_reader"], effectiveStations=["S001"])
PARAMS = dict(pass_date="2026-12-16", station_id="S001")
TODAY = date(2026, 12, 17)


class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = compile_draft(FOLDER)

    def test_exact_scope_and_closed_shanghai_date(self):
        for hour, expected in [(15, "INVALID_ARGUMENT"), (16, None)]:
            today = business_today(datetime(2026, 12, 16, hour, tzinfo=timezone.utc))
            self.assertEqual(authorize(self.plan, PARAMS, WHO, today), expected)
        for malformed in [dict(roles="station_reader"), dict(effectiveStations="S001")]:
            self.assertEqual(authorize(self.plan, PARAMS, WHO | malformed, TODAY), "FORBIDDEN")

    def test_driver_restricts_reads_and_restores_connection(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(FIXTURE + "CREATE TABLE unrelated(x);")
            with snapshot(db, self.plan.tables, monotonic() + 1):
                for sql in ["SELECT * FROM unrelated", "DELETE FROM vehicle_pass",
                            "ATTACH ':memory:' AS other", "SELECT load_extension('missing')",
                            "PRAGMA query_only=OFF"]:
                    with self.assertRaises(sqlite3.DatabaseError):
                        db.execute(sql)
            self.assertFalse(db.in_transaction)
            db.execute("INSERT INTO unrelated VALUES (1)")

    def test_wal_commit_after_manifest(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "source.db"
            with closing(sqlite3.connect(path)) as db, closing(sqlite3.connect(path)) as other:
                self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
                db.executescript(FIXTURE)
                with snapshot(db, self.plan.tables, monotonic() + 2):
                    self.assertEqual(db.execute(self.plan.manifest, PARAMS).fetchall(), [("PUBLISHED", 3)])
                    other.executescript("""
                        BEGIN;
                        INSERT INTO vehicle_pass VALUES ('2026-12-16','S001','NEW');
                        UPDATE station_manifest SET total=4 WHERE station_id='S001';
                        COMMIT;
                    """)
                    self.assertEqual(db.execute(self.plan.statement, PARAMS).fetchall(), [(3,)])
                with snapshot(db, self.plan.tables, monotonic() + 2):
                    self.assertEqual(db.execute(self.plan.statement, PARAMS).fetchall(), [(4,)])
                self.assertFalse(db.in_transaction)

    def test_progress_interrupt_and_reuse(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(FIXTURE)
            with self.assertRaises(TimeoutError):
                with snapshot(db, self.plan.tables, monotonic() + 0.02):
                    db.execute("SELECT count(*) FROM " + ",".join(["vehicle_pass"] * 11))
            self.assertFalse(db.in_transaction)
            self.assertEqual(db.execute("SELECT 1").fetchone(), (1,))
