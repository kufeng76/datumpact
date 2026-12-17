"""M1 regression cases for scoped reads and host connection boundaries."""
from contextlib import closing, nullcontext
from dataclasses import replace
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from dpr.executor import execute
from dpr.loader import PackageError, compile_draft
from tests.test_snapshot import FIXTURE, FOLDER, PARAMS, TODAY, WHO


class ScopeIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = compile_draft(FOLDER)

    def test_implicit_table_subquery_rejected(self):
        for file, field in [("query.sql", "statement"), ("contracts/source.odcs.yaml", "quality")]:
            with self.subTest(file=file), TemporaryDirectory() as work:
                folder = shutil.copytree(FOLDER, Path(work) / "draft")
                path = folder / file
                condition = "pass_date = :pass_date"
                path.write_text(path.read_text().replace(
                    condition, condition + " AND ('2026-12-16','S009','G') IN vehicle_pass", 1))
                with self.assertRaisesRegex(PackageError, field):
                    compile_draft(folder)

    def test_exact_scope_even_with_permissive_column_collation(self):
        for collation, other in [("NOCASE", "s001"), ("RTRIM", "S001 ")]:
            with self.subTest(collation=collation), closing(sqlite3.connect(":memory:")) as db:
                db.executescript(FIXTURE.replace("station_id TEXT", f"station_id TEXT COLLATE {collation}"))
                db.execute("UPDATE vehicle_pass SET station_id=? WHERE station_id='S001'", (other,))
                db.execute("UPDATE station_manifest SET station_id=? WHERE station_id='S001'", (other,))
                db.commit()
                result = execute(self.plan, lambda _: nullcontext(db), PARAMS, WHO, TODAY)
                self.assertEqual(result["status"], "NOT_READY", result)
                self.assertNotIn("data", result)

    def test_same_scope_on_quality_reconciliation_and_metric(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(FIXTURE.replace("station_id TEXT", "station_id TEXT COLLATE NOCASE"))
            db.executescript("INSERT INTO vehicle_pass VALUES ('2026-12-16','s001','A');")
            result = execute(self.plan, lambda _: nullcontext(db), PARAMS, WHO, TODAY)
            self.assertEqual(result.get("data"), {"vehicle_count": 3}, result)

    def test_only_plain_request_values_reach_sqlite(self):
        class AdaptedScope(str):
            def __conform__(self, protocol):
                return "S009"

        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(FIXTURE)
            trace = []
            db.set_trace_callback(trace.append)
            params = dict(PARAMS, station_id=AdaptedScope("S001"))
            result = execute(self.plan, lambda _: nullcontext(db), params, WHO, TODAY)
            self.assertEqual(result["status"], "INVALID_ARGUMENT", result)
            self.assertNotIn("data", result)
            self.assertEqual(trace, [])

    def test_malformed_identity_and_scope_denied_before_connection(self):
        for who, params, expected in [
            (dict(WHO, id="  "), PARAMS, "UNAUTHENTICATED"),
            (dict(WHO, effectiveStations=["S001\n"]), dict(PARAMS, station_id="S001\n"), "INVALID_ARGUMENT"),
            (WHO, {**PARAMS, 3: "unknown"}, "INVALID_ARGUMENT"),
        ]:
            with self.subTest(status=expected):
                result = execute(self.plan, lambda _: self.fail("connection acquired"), params, who, TODAY)
                self.assertEqual(result["status"], expected)
                self.assertNotIn("data", result)

    def test_numeric_affinity_cannot_merge_string_keys(self):
        with TemporaryDirectory() as work, closing(sqlite3.connect(":memory:")) as db:
            folder = shutil.copytree(FOLDER, Path(work) / "draft")
            binding = folder / "runtime.yaml"
            binding.write_text(binding.read_text().replace("^[A-Z]", "^[A-Z0-9]"))
            plan = compile_draft(folder)
            db.executescript(FIXTURE.replace("station_id TEXT", "station_id NUMERIC")
                             .replace("'S001'", "'1'"))
            result = execute(plan, lambda _: nullcontext(db), dict(PARAMS, station_id="001"),
                             dict(WHO, effectiveStations=["001"]), TODAY)
            self.assertEqual(result["status"], "NOT_READY")
            self.assertNotIn("data", result)

    def test_malformed_grant_lists_are_not_partially_trusted(self):
        for field in ("roles", "effectiveStations"):
            principal = dict(WHO, **{field: WHO[field] + [None]})
            result = execute(self.plan, lambda _: self.fail("connection acquired"),
                             PARAMS, principal, TODAY)
            self.assertEqual(result["status"], "FORBIDDEN")
