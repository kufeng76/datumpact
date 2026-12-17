from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from dpr.loader import PackageError, compile_draft

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
SOURCE = "contracts/source.odcs.yaml"
RESULT = "contracts/result.odcs.yaml"
BIND = "runtime.yaml"
PRODUCT = "product.odps.yaml"


class Loader(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / "draft"
        shutil.copytree(EXAMPLES / "station-volume", self.root)

    def test_both_drafts_without_fixtures(self):
        shutil.rmtree(self.root / "tests")
        self.assertEqual(compile_draft(self.root).name, "traffic.station_daily_volume")
        self.assertEqual(compile_draft(EXAMPLES / "project-overdue").column, "overdue_count")

    def reject(self, file, old, new, field):
        path = self.root / file
        original = path.read_text()
        self.assertIn(old, original)
        path.write_text(original.replace(old, new, 1))
        try:
            with self.assertRaises(PackageError) as caught:
                compile_draft(self.root)
            self.assertIn(file, str(caught.exception))
            self.assertIn(field, str(caught.exception))
        finally:
            path.write_text(original)

    def test_bad_links_and_unsupported_modes(self):
        for args in [
            (BIND, "version: 1.0.0", "version: 9.0.0", "product"),
            (BIND, "query.sql", "../query.sql", "statement"),
            (BIND, "pass_date, station_id]", "pass_date, station_id, extra]", "required"),
            (BIND, "distinctEvents", "missing", "checks"),
            (BIND, "block", "warn", "failureMode"),
            (BIND, "sameSnapshot", "eventual", "consistency"),
            (BIND, "principal.effectiveStations", "principal.roles", "allowedFrom"),
            (BIND, "product_id: traffic", "product_id: other", "mcp"),
            (BIND, "type: object", "type: object\n  $ref: https://invalid.example/x", "$ref"),
            (PRODUCT, "id: 34158cf4", "id: 94158cf4", "inputContracts"),
            (SOURCE, "v3.2.0", "v3.1.0", "apiVersion"),
            (SOURCE, "id: reconcileEvents", "id: distinctEvents", "quality"),
            (SOURCE, "type: sql", "type: custom", "quality"),
            (RESULT, "rowCount", "unknown", "quality"),
            (RESULT, "minimum: 0", "minimum: -1", "minimum"),
        ]:
            with self.subTest(args=args):
                self.reject(*args)

    def test_symlink_escape(self):
        query = self.root / "query.sql"
        outside = self.root.parent / "external"
        query.rename(outside)
        query.symlink_to(outside)
        with self.assertRaisesRegex(PackageError, "execution.statement"):
            compile_draft(self.root)

    def test_read_and_scope_guards_at_each_site(self):
        for file, field in [("query.sql", "statement"), (BIND, "manifest"), (SOURCE, "quality")]:
            for replacement in ["1=1 /* station_id = :station_id */", ":station_id = :station_id",
                                "event_id = :station_id", "station_id = :station_id OR 1=1",
                                "station_id = :station_id || :other", "station_id = :station_id; DELETE FROM x",
                                "station_id = :station_id AND load_extension('x')",
                                "station_id = :station_id AND 1 IN (SELECT 1 FROM vehicle_pass)"]:
                with self.subTest(file=file, replacement=replacement):
                    self.reject(file, "station_id = :station_id", replacement, field)
            self.reject(file, "SELECT ", "ATTACH 'x' AS x; SELECT ", field)
        self.reject(SOURCE, "FROM station_manifest", "FROM secrets", "quality")
        self.reject("query.sql", "vehicle_count", "wrong", "statement")

    def test_parameters_in_comments_and_strings_are_not_bindings(self):
        with (self.root / "query.sql").open("a") as query:
            query.write(" AND ':ignored' = ':ignored' -- :ignored\n")
        compile_draft(self.root)

    def test_reconciliation_covers_entire_batch(self):
        self.reject(SOURCE, "AND pass_date = :pass_date)",
                    "AND pass_date = :pass_date AND event_id != 'A')", "quality")
        self.reject(BIND, "AND station_id = :station_id", "AND station_id = :station_id AND total > 0", "manifest")

    def test_unsupported_result_arguments_and_cross_rule_duplicate(self):
        self.reject(RESULT, "metric: rowCount", "metric: rowCount, arguments: {limit: 1}", "quality")
        for file in [RESULT, BIND]:
            path = self.root / file
            path.write_text(path.read_text().replace("oneMetric", "distinctEvents"))
        with self.assertRaisesRegex(PackageError, "quality"):
            compile_draft(self.root)

    def test_integer_fact_fields_do_not_turn_facts_into_a_manifest(self):
        path = self.root / SOURCE
        path.write_text(path.read_text().replace("    quality:",
            "      - {name: amount, logicalType: integer, required: true}\n    quality:"))
        self.assertEqual(compile_draft(self.root).column, "vehicle_count")

    def test_exact_case_and_supported_rule_shape(self):
        self.reject("query.sql", "vehicle_count", "VEHICLE_COUNT", "statement")
        self.reject(BIND, " AS state", " AS STATE", "manifest")
        self.reject(SOURCE, "SELECT COUNT(*) -", "SELECT 1, COUNT(*) -", "quality")

    def test_output_lineage_and_port_version(self):
        self.reject(PRODUCT, "version: 1.0.0, contractId:", "version: '', contractId:", "inputPorts")
        self.reject(RESULT, "semanticType: measure",
                    "transformSourceObjects: [missing]\n        semanticType: measure", "transformSourceObjects")
