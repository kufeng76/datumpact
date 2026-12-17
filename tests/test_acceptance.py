from contextlib import closing
import sqlite3
import unittest

from dpr.acceptance import build
from tests.portability import exercise_variant
from tests.test_snapshot import FOLDER, FIXTURE, PARAMS, TODAY, WHO


class Acceptance(unittest.TestCase):
    def test_inventory_configuration_only(self):
        exercise_variant(build)

    def test_host_owns_connection_and_pending_transaction(self):
        run = build(FOLDER)
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(FIXTURE)
            db.execute("DELETE FROM vehicle_pass")
            result = run(db, PARAMS, WHO, TODAY)
            self.assertEqual(result["status"], "SOURCE_UNAVAILABLE")
            self.assertNotIn("data", result)
            self.assertTrue(db.in_transaction)
            db.rollback()
            self.assertEqual(run(db, PARAMS, WHO, TODAY)["data"], {"vehicle_count": 3})
            self.assertFalse(db.in_transaction)
