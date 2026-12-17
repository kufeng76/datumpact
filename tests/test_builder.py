from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from dpr.artifacts import capture, digest, verify
from dpr.builder import build, sample
from dpr.loader import PackageError
from tests.test_snapshot import WHO


class Builder(unittest.TestCase):
    def test_two_domains_and_exported_draft(self):
        for kind, expected in [("project", 2), ("station", 3)]:
            with self.subTest(kind=kind), TemporaryDirectory() as work:
                spec = sample(kind)
                package = build(spec)
                response = package.preview()
                self.assertEqual(list(response["data"].values()), [expected])
                path = Path(work) / "draft.zip"
                path.write_bytes(package.archive())
                with ZipFile(path) as z:
                    self.assertEqual(len(z.namelist()), 5)
                    self.assertFalse(any(name.endswith(".csv") for name in z.namelist()))
                    self.assertNotIn(b"INSERT INTO", b"".join(z.read(n) for n in z.namelist()))
                blob = capture(path)
                self.assertEqual(verify(blob, digest(blob)).status, "draft")
                self.assertEqual(package.plan.name, spec["name"])
                self.assertEqual(package.plan.description["purpose"], spec["purpose"])

    def test_different_parameters_and_tables(self):
        spec = sample("station")
        for key in ("ddl", "sql", "csv", "manifest"):
            spec[key] = spec[key].replace("vehicle_pass", "receipts").replace("station_id", "warehouse")
        spec["sql"] = spec["sql"].replace(":warehouse", ":site").replace(":pass_date", ":day")
        package = build(spec)
        self.assertEqual(package.params, {"day": "2026-12-16", "site": "S001"})
        self.assertEqual(list(package.preview()["data"].values()), [3])

    def test_no_fabricated_manifest_or_grant(self):
        spec = sample("station")
        for changes, status in [
            ({"manifest": ""}, "NOT_READY"),
            ({"scope": "S009"}, "FORBIDDEN"),
            ({"manifest": spec["manifest"].replace(",3", ",7")}, "CHECK_FAILED"),
            ({"csv": spec["csv"] + spec["csv"].splitlines()[1] + "\n"}, "CHECK_FAILED")]:
            with self.subTest(status=status):
                result = build(spec | changes).preview()
                self.assertEqual(result["status"], status)
                self.assertNotIn("data", result)

    def test_reject_raw_ddl_dialect_csv_and_unconfirmed_inputs(self):
        spec = sample("project")
        for change in [{"ddl": spec["ddl"] + " DROP TABLE batch;"},
                       {"sql": "SELECT * FROM x LIMIT 1"},
                       {"sql": spec["sql"] + " OR 1=1"},
                       {"sql": spec["sql"].replace(":dept", ":day")},
                       {"csv": "id,unknown\n1,2"}, {"manifest": "x,y\n1,2"},
                       {"confirmed": False}, {"confirmed": "true"}, {"principal": WHO},
                       {"unique": "bad, field"}, {"name": "../../path"}, {"version": "1/2"}]:
            with self.subTest(fields=list(change)), self.assertRaises(PackageError):
                build(spec | change)
