from contextlib import closing, nullcontext
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import time
import unittest

from dpr.executor import execute
from dpr.loader import compile_draft
from tests.test_snapshot import FIXTURE, FOLDER, PARAMS, WHO, TODAY


class Inject(sqlite3.Connection):
    before = None
    replace_sql = None

    def execute(self, sql, *args):
        if self.before:
            self.before(sql)
        if self.replace_sql and sql == self.replace_sql[0]:
            return super().execute(self.replace_sql[1])
        return super().execute(sql, *args)


class Execution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = compile_draft(FOLDER)

    def setUp(self):
        self.db = sqlite3.connect(":memory:", factory=Inject)
        self.addCleanup(self.db.close)
        self.db.executescript(FIXTURE)

    def query(self, status, plan=None):
        result = execute(plan or self.plan, lambda budget: nullcontext(self.db), PARAMS, WHO, TODAY)
        self.assertEqual(result["status"], status, result)
        self.assertEqual("data" in result, status == "OK")
        self.assertFalse(self.db.in_transaction)
        self.assertTrue(result["trace_id"])
        self.assertGreaterEqual(result["duration_ms"], 0)
        self.assertEqual(result["product"], "traffic.station_daily_volume")
        self.assertEqual(result["version"], "1.0.0")
        self.assertNotIn("S001", str(result))
        self.assertNotIn("local", str(result))
        return result

    def test_no_connection_on_rejection(self):
        for params, identity, status in [
            (PARAMS, None, "UNAUTHENTICATED"),
            (PARAMS, WHO | dict(roles=[]), "FORBIDDEN"),
            (PARAMS | dict(station_id="S009"), WHO, "FORBIDDEN"),
            (PARAMS | dict(today="2026-12-18"), WHO, "INVALID_ARGUMENT"),
            (PARAMS | dict(pass_date="2026-02-29"), WHO, "INVALID_ARGUMENT"),
        ]:
            result = execute(self.plan, lambda _: self.fail("access before authorization"),
                             params, identity, TODAY)
            self.assertEqual(result["status"], status)
            self.assertNotIn("data", result)
            self.assertTrue(result["trace_id"])

    def test_manifest_and_scalar_shape_fail_closed(self):
        for sql in ["SELECT 'PUBLISHED' AS state, -1 AS expected_rows",
                    "SELECT 'PUBLISHED' AS state, NULL AS expected_rows",
                    "SELECT 'PUBLISHED' AS state, 0.5 AS expected_rows"]:
            self.db.replace_sql = self.plan.manifest, sql
            self.assertEqual(self.query("CHECK_FAILED")["rule"], "manifest")
        for sql in ["SELECT NULL", "SELECT '0'", "SELECT 0,0", "SELECT 0 WHERE 0",
                    "SELECT 0 UNION ALL SELECT 0"]:
            self.db.replace_sql = self.plan.checks[0].query, sql
            self.assertEqual(self.query("CHECK_FAILED")["rule"], "distinctEvents")

    def test_first_failure_stops_and_does_not_leak(self):
        self.db.executescript("INSERT INTO vehicle_pass VALUES ('2026-12-16','S001','A');")
        queries = []
        self.db.set_trace_callback(queries.append)
        result = self.query("CHECK_FAILED")
        self.assertEqual(result["rule"], "distinctEvents")
        self.assertEqual(sum(s.startswith("SELECT") for s in queries), 2)
        self.assertNotIn("vehicle_pass", str(result))

    def test_bad_output(self):
        for sql in ["SELECT 1 AS wrong", "SELECT 1 AS vehicle_count, 2 AS extra",
                    "SELECT 3.0 AS vehicle_count", "SELECT -1 AS vehicle_count",
                    "SELECT 0 AS vehicle_count WHERE 0", "SELECT 1 AS vehicle_count UNION ALL SELECT 2"]:
            self.db.replace_sql = self.plan.statement, sql
            self.assertEqual(self.query("OUTPUT_INVALID")["stage"], "output")

    def test_source_error_does_not_disclose_database_details(self):
        self.db.execute("DROP TABLE vehicle_pass")
        failure = self.query("SOURCE_UNAVAILABLE")
        self.assertNotIn("vehicle_pass", str(failure))
        self.assertNotIn("Traceback", str(failure))

    def test_deadline_includes_connection_wait_and_sql(self):
        plan = replace(self.plan, timeout=0.02)
        def acquire(budget):
            time.sleep(budget + 0.005)
            return nullcontext(self.db)
        failure = execute(plan, acquire, PARAMS, WHO, TODAY)
        self.assertEqual(failure["status"], "TIMEOUT")
        self.assertNotIn("data", failure)
        self.db.replace_sql = plan.statement, "SELECT count(*) FROM " + ",".join(["vehicle_pass"] * 11)
        self.query("TIMEOUT", plan)
        self.db.replace_sql = None
        self.assertEqual(self.query("OK")["data"], {"vehicle_count": 3})

    def test_wal_full_request_and_next_request(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "source.db"
            with closing(sqlite3.connect(path, factory=Inject)) as reader, closing(sqlite3.connect(path)) as writer:
                self.assertEqual(reader.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
                reader.executescript(FIXTURE)
                def commit_after_manifest(sql):
                    if sql == self.plan.checks[0].query:
                        reader.before = None
                        writer.executescript("""
                            BEGIN;
                            INSERT INTO vehicle_pass VALUES ('2026-12-16','S001','NEW');
                            UPDATE station_manifest SET total=4 WHERE station_id='S001';
                            COMMIT;
                        """)
                reader.before = commit_after_manifest
                self.db = reader
                first = self.query("OK")
                self.assertEqual(first["data"], {"vehicle_count": 3})
                second = self.query("OK")
                self.assertEqual(second["data"], {"vehicle_count": 4})
                self.assertNotEqual(first["trace_id"], second["trace_id"])

    def test_invalid_logical_date_blocks_metric(self):
        folder = FOLDER.parent / "project-overdue"
        plan = compile_draft(folder)
        self.db.executescript((folder / "tests/fixture.sql").read_text())
        self.db.execute("UPDATE project_daily SET planned_end_date='2026-02-30' WHERE project_id='A'")
        self.db.commit()
        result = execute(plan, lambda _: nullcontext(self.db), dict(day="2026-12-16", dept="D01"),
                         dict(id="tester", roles=["project_reader"], effectiveDepartments=["D01"]), TODAY)
        self.assertEqual(result["status"], "CHECK_FAILED")
        self.assertNotIn("data", result)
        self.assertNotIn("2026-02-30", str(result))

    def test_lock_wait_respects_budget_and_restores_busy_timeout(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "locked.db"
            with closing(sqlite3.connect(path, timeout=2)) as reader, closing(sqlite3.connect(path)) as writer:
                writer.executescript(FIXTURE + "BEGIN EXCLUSIVE;")
                self.db = reader
                start = time.monotonic()
                self.query("TIMEOUT", replace(self.plan, timeout=0.04))
                self.assertLess(time.monotonic() - start, 1)
                self.assertEqual(reader.execute("PRAGMA busy_timeout").fetchone(), (2000,))
                writer.rollback()
                self.query("OK")
