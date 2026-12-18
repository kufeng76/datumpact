import unittest

from dpr import builder
from dpr.loader import PackageError, compile_package

DDL = """CREATE TABLE receipts (
    received_on DATE NOT NULL, warehouse TEXT NOT NULL, receipt_id INTEGER NOT NULL,
    phase TEXT NOT NULL)"""
SQL = """SELECT COUNT(*) AS accepted FROM receipts
    WHERE warehouse = :site AND received_on = :biz_day AND phase = 'OK'"""


class Authoring(unittest.TestCase):
    def propose(self, **kwargs):
        self.assertTrue(hasattr(builder, "propose"), "Missing SQL-to-DPS builder")
        return builder.propose(**(dict(sql=SQL, ddl=DDL, profile="station") | kwargs))

    def test_generic_draft_compiles_and_requires_evidence_and_review(self):
        draft = self.propose()
        self.assertEqual(len(draft["files"]), 5)
        plan = compile_package(draft["files"])
        self.assertEqual((plan.day, plan.scope, plan.column), ("biz_day", "site", "accepted"))
        self.assertEqual(plan.status, "draft")
        spec = draft["spec"]
        self.assertEqual(spec["unique"], "receipt_id")
        self.assertFalse(spec["confirmed"])
        self.assertFalse(spec["csv"] or spec["manifest"])
        with self.assertRaises(PackageError):
            builder.build(spec, active=True)
        spec.update(confirmed=True, day="2026-12-16", scope="S001",
                    csv="received_on,warehouse,receipt_id,phase\n2026-12-16,S001,1,OK\n2026-12-16,S001,2,HOLD")
        self.assertEqual(builder.build(spec).preview()["status"], "NOT_READY")
        spec.update(manifest="received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,2")
        self.assertEqual(builder.build(spec).preview()["data"], {"accepted": 1})
        self.assertEqual(builder.build(spec | {"scope": "S009"}).preview()["status"], "FORBIDDEN")

    def test_suggestion_reflects_editor_metadata(self):
        plan = compile_package(self.propose(name="stock.entries", version="2.0.0",
                                            purpose="入库", ready="CLOSED")["files"])
        self.assertEqual((plan.name, plan.version, plan.ready, plan.description["purpose"]),
                         ("stock.entries", "2.0.0", "CLOSED", "入库"))

    def test_ambiguous_unique_key_requires_choice(self):
        ddl = DDL.replace("phase TEXT", "item_id TEXT")
        sql = SQL.split(" AND phase")[0]
        with self.assertRaisesRegex(PackageError, "唯一键"):
            self.propose(sql=sql, ddl=ddl)
        self.assertEqual(self.propose(sql=sql, ddl=ddl, unique="item_id")["spec"]["unique"], "item_id")

    def test_fail_closed_before_suggesting_files(self):
        for changes in [dict(sql=SQL + " OR 1=1"), dict(sql=SQL + "; DELETE FROM receipts"),
                        dict(sql=SQL + " AND phase = :extra"), dict(ddl=DDL + "; DROP TABLE receipts"),
                        dict(sql=SQL.replace("phase", "unknown")), dict(profile="admin"),
                        dict(unique="warehouse"), dict(sql=SQL + " " * 8200)]:
            with self.subTest(changes=list(changes)), self.assertRaises(PackageError):
                self.propose(**changes)


class StudioIntake(unittest.TestCase):
    def test_repair_keeps_names_and_quoted_literals(self):
        from dpr.authoring.inputs import adapt_query, inspect_sql
        candidate = ("SELECT COUNT(*) AS total FROM receipts WHERE received_on = :day "
                     "AND warehouse = :scope AND phase != ':day'")
        adapted = adapt_query(SQL, candidate, DDL)
        self.assertEqual(inspect_sql(adapted["sql"], DDL)[2:], inspect_sql(SQL, DDL)[2:])
        self.assertIn("phase != ':day'", adapted["sql"])
        self.assertEqual(adapted["output"], "accepted")
        swapped = adapt_query(SQL.replace(":site", ":day").replace(":biz_day", ":scope"), candidate, DDL)
        self.assertIn("received_on = :scope", swapped["sql"])
        with self.assertRaises(PackageError):
            adapt_query(SQL, candidate.replace("warehouse =", "phase ="), DDL)

    def test_manifest_hint_preserves_source_line_and_does_not_infer_readiness(self):
        from dpr.authoring.sandbox import states, starter
        spec = starter("custom")
        self.assertEqual((spec["day"], spec["scope"], spec["ready"]), ("2026-12-16", "S001", "READY"))
        data = "received_on,warehouse,state,expected_rows\r\n2026-12-16,S001,WAIT,2\r\n"
        self.assertEqual(states(SQL, DDL, data)["rows"], [[2, "2026-12-16", "S001", "WAIT"]])
        self.assertFalse(states(SQL, DDL, data.replace("state", "missing"))["rows"])
        self.assertFalse(states(SQL, DDL, "")["rows"])
