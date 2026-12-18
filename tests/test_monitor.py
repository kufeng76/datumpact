from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from dpr.console import Workspace, application
from dpr.host import Host
from tests.test_console import ORIGIN, PARAMS, PROJECT


class Monitor(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name) / "studio"
        self.workspace = Workspace(self.home)
        self.events = self.workspace.service.events
        self.client = TestClient(application(self.workspace, "admin", ORIGIN), base_url=ORIGIN)
        self.headers = {"Origin": ORIGIN, "X-DPR-Console": "admin"}

    def call(self, action="monitor", code=200, **body):
        response = self.client.post("/console/" + action, headers=self.headers, json=body)
        self.assertEqual(response.status_code, code, response.text[:160])
        if code != 200:
            self.assertNotIn("data", response.json())
        return response.json()

    def query(self, dept):
        return self.call("query", name=PROJECT, parameters=dict(PARAMS, dept=dept))

    def test_empty_and_simulated_queries_do_not_count(self):
        self.call("query", name=PROJECT, parameters=PARAMS, scenario="mismatch")
        view = self.call()
        self.assertEqual(view["total"], 0)
        self.assertEqual(view["issues"], [])
        self.assertEqual(view["records"], [])
        self.assertIsNone(view["p95_ms"])
        self.assertIsNone(view["average_ms"])
        self.assertIsNone(view["success_pct"])

    def test_shared_service_redaction_and_quality_classification(self):
        for dept in ("D01", "D06", "D04", "D09", "D03"):
            self.query(dept)
        response = self.client.post("/v1/products/" + PROJECT + "/query",
                                    headers={"Authorization": "Bearer " + self.workspace.token},
                                    json=dict(PARAMS, dept="D03"))
        self.assertEqual(response.status_code, 422)
        view = self.call()
        self.assertEqual(view["total"], 6)
        self.assertEqual(view["counts"], dict(OK=2, NOT_READY=1, CHECK_FAILED=2, FORBIDDEN=1))
        self.assertEqual(view["pending"], 3)
        self.assertEqual(view["success_pct"], 33.33)
        self.assertEqual(sum(row["total"] for row in view["trend"]), 6)
        self.assertEqual(sum(row["quality"] for row in view["trend"]), 3)
        self.assertEqual(len(view["issues"]), 2)
        group = view["issues"][0]
        self.assertEqual((group["stage"], group["rule"], group["total"]), ("quality", "reconcile", 2))
        detail = self.call(trace_id=response.json()["trace_id"])
        self.assertEqual(detail["matched"], 1)
        self.assertEqual(detail["records"][0]["rule"], "reconcile")
        self.assertEqual(detail["total"], 6)
        for secret in (self.workspace.token, "D03", "D09", "scope_key",
                       "SELECT ", "'data'", "'checks'", "'parameters'", "'principal'"):
            self.assertNotIn(secret, str(view))

    def test_observation_is_authorized_scoped_and_passive(self):
        def health(dept):
            return self.call("monitor-health", name=PROJECT, parameters=dict(PARAMS, dept=dept))
        self.query("D03")
        self.query("D01")
        with patch.object(Host, "acquire", side_effect=AssertionError("unexpected probe")):
            self.assertEqual(health("D03")["observation"], "CHECK_FAILED")
            self.assertEqual(health("D01")["observation"], "OK")
            self.assertEqual(health("D06")["observation"], "UNKNOWN")
            self.assertEqual(health("D09"), {"status": "FORBIDDEN"})
            self.assertEqual(self.call()["total"], 2)
            self.assertNotIn("scope", health("D01"))

    def test_acknowledgement_is_per_trace_immutable_and_survives_restart(self):
        event = self.query("D03")
        trace_id = event["trace_id"]
        before = self.events.trace(trace_id)
        saved = self.call("monitor-ack", trace_id=trace_id)
        self.assertTrue(saved["acknowledged_at"])
        self.assertEqual(saved, self.call("monitor-ack", trace_id=trace_id))
        self.assertEqual(before, self.events.trace(trace_id))
        self.assertEqual(self.call(pending=True)["matched"], 0)
        fresh = self.query("D03")
        restored = Workspace(self.home)
        view = restored.dispatch("monitor", dict(pending=True))
        self.assertEqual(view["pending"], 1)
        self.assertEqual(view["issues"][0]["total"], 2)
        self.assertEqual([r["trace_id"] for r in view["records"]], [fresh["trace_id"]])
        self.assertEqual(self.call(trace_id=trace_id)["records"][0]["acknowledged_at"], saved["acknowledged_at"])
        self.assertEqual(self.call("monitor-health", name=PROJECT, parameters=dict(PARAMS, dept="D03"))
                         ["observation"], "CHECK_FAILED")
        for bad in ("0"*32, self.query("D06")["trace_id"], self.query("D09")["trace_id"]):
            self.call("monitor-ack", code=400, trace_id=bad)

    def test_windows_versions_percentile_and_stable_paging(self):
        now = datetime.now(timezone.utc)
        with closing(sqlite3.connect(self.events.path)) as db, db:
            for i in range(1, 25):
                age = {21: 2, 22: 25, 23: 170, 24: -1}.get(i, .5)
                db.execute("INSERT INTO traces VALUES (?,?,?,?,?,?,?,?)",
                           (f"{i:032x}", "demo.items", "2" if i == 21 else "1", "output", "OK",
                            None, i, (now - timedelta(hours=age)).isoformat()))
        view = self.call(hours=1)
        self.assertEqual((view["total"], view["average_ms"], view["p95_ms"]), (20, 10.5, 19))
        self.assertEqual(view["success_pct"], 100)
        self.assertEqual(len(view["records"]), 10)
        self.query("D01")
        more = self.call(hours=1, page=2, until=view["until"])
        ids = [r["trace_id"] for r in view["records"] + more["records"]]
        self.assertEqual(len(set(ids)), 20)
        self.assertEqual(self.call(product="demo.items")["total"], 21)
        self.assertEqual(self.call(product="demo.items", version="2")["total"], 1)
        self.assertEqual(self.call(product="demo.items", hours=168)["total"], 22)
        self.assertEqual(self.call(product="demo.items", hours=1, status="TIMEOUT")["matched"], 0)

    def test_trend_places_boundary_events_in_the_correct_bucket(self):
        end = datetime(2026, 1, 3, tzinfo=timezone.utc)
        start = end - timedelta(hours=1)
        shift = timedelta(microseconds=1)
        edge = start + timedelta(minutes=5)
        with closing(sqlite3.connect(self.events.path)) as db, db:
            for i, t in enumerate((start-shift, start, edge-shift, edge, end, end+shift)):
                db.execute("INSERT INTO traces VALUES (?,?,?,?,?,?,?,?)",
                           (f"{i:032x}", "demo.items", "1", "output", "OK", None, 1, t.isoformat()))
        view = self.call(hours=1, until=end.isoformat())
        self.assertEqual(view["total"], 4)
        self.assertEqual([b["total"] for b in view["trend"]], [2, 1] + [0]*9 + [1])

    def test_legacy_events_and_rebound_source(self):
        event = self.query("D03")
        with closing(sqlite3.connect(self.events.path)) as db, db:
            db.executescript("DROP TABLE monitor_ack; DROP INDEX trace_time; DROP INDEX trace_product_time;")
        upgraded = Workspace(self.home)
        self.assertEqual(upgraded.dispatch("monitor", {})["records"][0]["trace_id"], event["trace_id"])
        request = dict(name=PROJECT, parameters=dict(PARAMS, dept="D03"))
        host = Host(self.home)
        sha = next(r["sha256"] for r in host.catalog.list() if r["name"] == PROJECT)
        with patch.object(Host, "binding", return_value="another-source"):
            self.assertEqual(upgraded.dispatch("monitor-health", request), {"status": "SOURCE_UNAVAILABLE"})
            principal = dict(id="test", roles=["project_reader"], effectiveDepartments=["D01"])
            self.assertEqual(host.trial(sha, PARAMS, principal)["status"], "OK")
            host.approve(sha)
            host.activate(sha)
            self.assertEqual(upgraded.dispatch("monitor-health", request)["observation"], "UNKNOWN")
        self.assertEqual(upgraded.dispatch("monitor", {})["total"], 1)

    def test_only_quality_records_are_pending_and_grouped_by_version_stage_and_rule(self):
        with closing(sqlite3.connect(self.events.path)) as db, db:
            for i, (v, stage, status, rule) in enumerate([
                    ("1", "output", "OUTPUT_INVALID", None), ("2", "output", "OUTPUT_INVALID", None),
                    ("2", "output", "OUTPUT_INVALID", "rows"), ("2", "query", "TIMEOUT", None),
                    ("2", "connection", "SOURCE_UNAVAILABLE", None), ("2", "authorization", "INVALID_ARGUMENT", None)]):
                db.execute("INSERT INTO traces VALUES (?,?,?,?,?,?,?,?)",
                           (f"{i:032x}", "demo.items", v, stage, status, rule, 1, datetime.now(timezone.utc).isoformat()))
        view = self.call(pending=True)
        self.assertEqual((view["total"], view["matched"], len(view["issues"])), (6, 3, 3))
        group = self.call(product="demo.items", version="2", status="OUTPUT_INVALID", stage="output", rule="")
        self.assertEqual(group["matched"], 1)
        self.assertIsNone(group["records"][0]["rule"])

    def test_monitor_is_admin_only_and_rejects_ambiguous_inputs(self):
        for action in ("monitor", "monitor-ack", "monitor-health"):
            for change in ({"Origin": "http://elsewhere"}, {"X-DPR-Console": self.workspace.token}):
                reply = self.client.post("/console/" + action, headers=self.headers | change, json={})
                self.assertEqual(reply.status_code, 403)
        for bad in [dict(hours=True), dict(hours=2), dict(page=-1), dict(page=True), dict(version="1"),
                    dict(status="invented"), dict(pending=1), dict(trace_id="..."), dict(stage=[]),
                    dict(until="2099-01-01"), dict(product={}), dict(sql="SELECT 1")]:
            self.call(code=400, **bad)
        self.call("monitor-ack", code=400, trace_id="1"*32, note="secret")
        self.call("monitor-health", code=400, name=PROJECT, parameters=PARAMS, principal={})
