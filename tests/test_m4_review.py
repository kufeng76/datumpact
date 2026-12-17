"""Release review regressions using only local synthetic plans."""
from dataclasses import replace
import unittest
from unittest.mock import Mock

from dpr.demo import bundled
from dpr.doris import Doris, check_layout
from dpr.loader import PackageError
from dpr.remote import MySQL, mysql_sql
from tests.test_snapshot import PARAMS


class M4Review(unittest.TestCase):
    def test_doris_requires_actual_layout_clauses(self):
        for ddl in (
            'ENGINE=OLAP\nUNIQUE KEY(A)\nCOMMENT "DUPLICATE KEY"\nDISTRIBUTED BY HASH(A) BUCKETS 1',
            'ENGINE=OLAP\nDUPLICATE KEY(A)\nCOMMENT "BUCKETS 1"\nDISTRIBUTED BY HASH(A) BUCKETS 10',
            'ENGINE=OLAP\nUNIQUE KEY(A)\n/* DUPLICATE KEY(A) */\nDISTRIBUTED BY HASH(A) BUCKETS 1',
            'ENGINE=OLAP\nUNIQUE KEY(A)\nCOMMENT "x\nDUPLICATE KEY(A)\n"\nDISTRIBUTED BY HASH(A) BUCKETS 1',
        ):
            with self.subTest(ddl=ddl), self.assertRaises(PackageError):
                check_layout(ddl)

    def test_doris_forbids_switching_scope_in_a_session(self):
        plan, _ = bundled("traffic.station_daily_volume")
        session = Doris(Mock(), plan)
        session.command = Mock(return_value=([], ((1, "PUBLISHED", 3, 3, 3, 0),)))
        session.read(plan.manifest, PARAMS, 1e20)
        with self.assertRaises(PackageError):
            session.read(plan.statement, PARAMS | {"station_id": "S002"}, 1e20)

    def test_mysql_rejects_implicit_casts_and_raw_projections(self):
        plan, _ = bundled("project.overdue_count")
        for sql in [plan.statement + " AND status != 0", plan.statement + " AND status = :day",
                    plan.statement.replace("COUNT ( * )", "project_id"),
                    plan.statement + " AND status = '+status COLLATE BINARY ='"]:
            with self.subTest(sql=sql), self.assertRaises(PackageError):
                MySQL(Mock(), replace(plan, statement=sql))
        bad = replace(plan.checks[0], query=plan.checks[0].query + " AND status != 0")
        with self.assertRaises(PackageError):
            MySQL(Mock(), replace(plan, checks=(bad, *plan.checks[1:])))

    def test_mysql_bounds_returned_rows_before_driver_buffering(self):
        plan, _ = bundled("project.overdue_count")
        for sql in [plan.statement, plan.manifest, *(r.query for r in plan.checks)]:
            self.assertTrue(mysql_sql(plan, sql)[0].endswith(" LIMIT 2"))

    def test_incomplete_remote_metadata_fails_closed(self):
        plan, _ = bundled("traffic.station_daily_volume")
        for reader in (MySQL(Mock(), plan), Doris(Mock(), plan)):
            reader.command = Mock(return_value=([], ()))
            with self.subTest(driver=type(reader).__name__), self.assertRaises(PackageError):
                reader.begin(1e20)
        for row in [(), (1, "PUBLISHED", 3, 3, 3), (None, "PUBLISHED", 3, 3, 3, 0)]:
            reader = Doris(Mock(), plan)
            reader.command = Mock(return_value=([], (row,)))
            with self.subTest(row=row), self.assertRaises(PackageError):
                reader.read(plan.manifest, PARAMS, 1e20)

    def test_invalid_metadata_is_a_redacted_source_error(self):
        from contextlib import nullcontext
        from unittest.mock import patch
        from dpr.executor import execute
        from dpr.remote import acquire
        from tests.test_snapshot import WHO, TODAY

        plan, _ = bundled("traffic.station_daily_volume")
        source = dict(driver="mysql", port=33333, user="dpr_reader", database="dpr_lab",
                      tables=list(plan.tables), product=plan.name, role=plan.role, grants=plan.grants)
        driver = Mock(Error=RuntimeError)
        driver.connect.return_value = nullcontext(Mock())
        responses = [([], (("8.0.45",),)), ([], ((),))]
        with patch.dict("sys.modules", pymysql=driver), patch.dict("os.environ", DPR_LAB_PASSWORD="dummy"), \
                patch.object(MySQL, "command", side_effect=responses):
            reply = execute(plan, lambda left: acquire(plan, source, left), PARAMS, WHO, TODAY)
        self.assertEqual(reply["status"], "SOURCE_UNAVAILABLE")
        self.assertNotIn("data", reply)
        self.assertNotIn("dummy", str(reply))
