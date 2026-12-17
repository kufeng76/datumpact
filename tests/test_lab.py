from contextlib import nullcontext
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from dpr.demo import bundled
from dpr.executor import execute
from dpr.host import Host
from dpr.loader import PackageError
from dpr.remote import mysql_sql, validate_binding
from tests.test_snapshot import WHO, PARAMS, TODAY


class Remote(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, _ = bundled("traffic.station_daily_volume")
        cls.source = dict(driver="mysql", database="dpr_lab", port=34567, user="dpr_reader",
                          tables=sorted(cls.plan.tables), role=cls.plan.role, grants=cls.plan.grants,
                          product=cls.plan.name)

    def test_binding_is_host_only_loopback_and_pinned(self):
        validate_binding(self.plan, self.source)
        for extra in (dict(driver="other"), dict(port=True), dict(path="/tmp/test"), dict(host="other"),
                      dict(user="root"), dict(database="dpr_lab.bad"), dict(password="raw")):
            with self.subTest(extra=extra), self.assertRaises(PackageError):
                validate_binding(self.plan, self.source | extra)
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "host.json"
            source = self.source | {"driver": "unsupported", "path": "/tmp/db"}
            config.write_text(json.dumps(dict(sources={self.plan.connection: source}, identities={})))
            with self.assertRaises(PackageError):
                Host(tmp).binding(self.plan)

    def test_parameterized_mysql_dialect_and_all_checks(self):
        for name in ("project.overdue_count", "traffic.station_daily_volume"):
            plan, _ = bundled(name)
            for sql in [plan.statement, plan.manifest, *(r.query for r in plan.checks)]:
                rendered, keys = mysql_sql(plan, sql)
                self.assertEqual(set(keys), {plan.day, plan.scope})
                self.assertEqual(rendered.count("%s"), len(keys))
                self.assertNotIn("COLLATE BINARY", rendered)
                self.assertNotIn("+0 days", rendered)
                self.assertNotIn("COUNT (", rendered)
        for suffix in ("; DROP TABLE x", " /*! UPDATE x */", " AND SLEEP(1)", " AND id = 'a\\b'"):
            with self.assertRaises(PackageError):
                changed = replace(self.plan, statement=self.plan.statement + suffix)
                mysql_sql(changed, changed.statement)

    def test_denied_before_remote_acquisition(self):
        connect = Mock(side_effect=AssertionError)
        reply = execute(self.plan, connect, PARAMS | {"station_id": "S009"}, WHO, TODAY)
        self.assertEqual(reply["status"], "FORBIDDEN")
        self.assertNotIn("data", reply)
        connect.assert_not_called()

    def test_doris_only_exact_contract_and_single_scan(self):
        from dpr.doris import compile_scan
        scan = compile_scan(self.plan)
        self.assertEqual(scan.upper().count("FROM "), 1)
        self.assertEqual(scan.count("%s"), 2)
        for changed in (replace(self.plan, statement=self.plan.statement + " AND event_id != 'x'"),
                        replace(self.plan, checks=self.plan.checks[::-1]),
                        replace(self.plan, checks=self.plan.checks[:1]),
                        replace(self.plan, checks=(replace(self.plan.checks[0], expected=1), self.plan.checks[1])),
                        bundled("project.overdue_count")[0]):
            with self.assertRaises(PackageError):
                compile_scan(changed)

    def test_doris_does_not_requery_between_checks(self):
        from dpr.doris import Doris
        reader = Doris(Mock(), self.plan)
        reader.command = Mock(return_value=([], ((1, "PUBLISHED", 3, 3, 3, 0),)))
        for sql in (self.plan.manifest, *(r.query for r in self.plan.checks), self.plan.statement):
            cols, rows = reader.read(sql, PARAMS, 1e20)
        self.assertEqual((cols, rows), (["vehicle_count"], [(3,)]))
        reader.command.assert_called_once()


    def test_doris_inconsistent_envelope_and_no_reuse(self):
        from dpr.doris import Doris
        for row, status in [
            ((1, "PUBLISHED", 0, 0, 0, 0), "OK"),
            ((0, None, None, 0, 0, 0), "NOT_READY"),
            ((2, "PUBLISHED", 0, 0, 0, 0), "CHECK_FAILED"),
            ((1, "PUBLISHED", 1, 1, 1, 1), "CHECK_FAILED"),
            ((1, "PUBLISHED", 1, 1, 0, 0), "CHECK_FAILED"),
            ((1, "PUBLISHED", 4, 3, 3, 0), "CHECK_FAILED"),
        ]:
            reader = Doris(Mock(), self.plan)
            reader.command = Mock(return_value=([], (row,)))
            reply = execute(self.plan, lambda seconds: nullcontext(reader), PARAMS, WHO, TODAY)
            self.assertEqual(reply["status"], status)
            self.assertEqual("data" in reply, status == "OK")
            reader.command.assert_called_once()

    def test_doris_rejects_extra_grants(self):
        from dpr.doris import check_grants
        grants = dict(Roles="", GlobalPrivs=None, CatalogPrivs=None,
                      DatabasePrivs="internal.information_schema: Select_priv; internal.mysql: Select_priv",
                      TablePrivs="internal.dpr_lab.dpr_batch: Select_priv", ColPrivs=None,
                      ResourcePrivs=None, WorkloadGroupPrivs="normal: Usage_priv")
        check_grants(grants)
        for scope in ("GlobalPrivs", "CatalogPrivs", "TablePrivs", "Roles", "DatabasePrivs"):
            with self.assertRaises(PackageError):
                check_grants(grants | {scope: "Load_priv"})

    def test_doris_rejects_table_and_account_drift(self):
        from dpr.doris import check_grants, check_layout
        with self.assertRaises(PackageError):
            check_grants(dict(Roles="", GlobalPrivs=None, CatalogPrivs=None, ColPrivs=None,
                              ResourcePrivs=None, DatabasePrivs=None))
        ddl = "ENGINE=OLAP\nDUPLICATE KEY(a)\nDISTRIBUTED BY HASH(a) BUCKETS 1\nPROPERTIES ()"
        check_layout(ddl)
        for bad in (ddl.replace("DUPLICATE", "UNIQUE"), ddl.replace("1", "10"),
                    ddl.replace("OLAP", "MYSQL"), ddl.replace("DISTRIBUTED", "PARTITION BY RANGE(a) DISTRIBUTED")):
            with self.assertRaises(PackageError):
                check_layout(bad)
