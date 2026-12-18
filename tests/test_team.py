from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from starlette.testclient import TestClient

from dpr.builder import sample
from dpr.console import Workspace, application
from dpr.host import Host
from tests.test_console import ORIGIN, PROJECT, PARAMS


class Team(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "studio"
        self.restart()
        self.spec = sample("project")

    def restart(self):
        self.ws = Workspace(self.home)
        self.client = TestClient(application(self.ws, "root", ORIGIN), base_url=ORIGIN)

    def call(self, key, action, code=200, **body):
        reply = self.client.post("/console/" + action, json=body,
                                 headers={"Origin": ORIGIN, "X-DPR-Console": key})
        self.assertEqual(reply.status_code, code, action)
        if code != 200:
            self.assertEqual(set(reply.json()), {"error"})
        return reply.json()

    def issue(self, name, role, **options):
        return self.call("root", "member-save", name=name, role=role, **options)["key"]

    def submit(self, key, spec=None):
        spec = spec or self.spec
        proof = self.call(key, "preview", spec=spec, expected=2)["proof"]
        return self.call(key, "submit", spec=spec, proof=proof, expected=2)["id"]

    def test_admin_only_rotation_revocation_and_restart(self):
        dev = self.issue("alice", "developer")
        self.assertEqual(self.call(dev, "catalog")["session"]["name"], "alice")
        self.call(dev, "members", 403)
        self.call(dev, "member-save", 403, name="me", role="reviewer")
        self.call(self.ws.token, "members", 403)
        self.call("root", "member-save", 400, name="admin", role="operator")
        self.call("root", "member-save", 400, name="x", role="admin")
        self.call("root", "member-save", 400, name="alice", role="reviewer")
        self.call("root", "member-save", 400, name="alice", role="reviewer", revision=True)
        self.assertNotIn(dev, str(self.call("root", "members")))
        for path in self.home.glob("*.sqlite*"):
            self.assertNotIn(dev.encode(), path.read_bytes())
        new = self.issue("alice", "reviewer", revision=1)
        self.call(dev, "catalog", 403)
        self.call("root", "member-revoke", 400, name="alice", revision=1)
        self.restart()
        self.assertEqual(self.call(new, "catalog")["session"]["role"], "reviewer")
        self.call("root", "member-revoke", name="alice", revision=2)
        self.call(new, "catalog", 403)
        self.restart()
        self.call(new, "catalog", 403)
        self.call("root", "member-save", 400, name="alice", role="operator")
        self.assertEqual([i["action"] for i in self.call("root", "members")["history"]],
                         ["revoke", "update", "create"])

    def test_developer_can_map_samples_without_expanding_team_access(self):
        developer = self.issue("alice", "developer")
        spec = self.call(developer, "sample", profile="orders")
        request = dict(sql=spec["sql"], ddl=spec["ddl"], profile=spec["profile"],
                       rows=spec["csv"].replace("S001", "BR021"),
                       manifest=spec["manifest"].replace("S001", "BR021"),
                       original="BR021", target="S001")
        result = self.call(developer, "remap", **request)
        self.assertEqual(result["csv"], spec["csv"])
        self.assertEqual(result["manifest"], spec["manifest"])
        self.call(developer, "remap", 400, **(request | {"target": "BR999"}))
        self.call(developer, "query", 403, name=PROJECT, parameters=PARAMS)
        self.assertNotIn("workspace", self.call(developer, "catalog"))
        for role in ("consumer", "operator", "reviewer"):
            grants = dict(product=PROJECT, scope="D01") if role == "consumer" else {}
            self.call(self.issue(role, role, **grants), "remap", 403, **request)

    def test_explicit_action_matrix_and_credential_separation(self):
        forbidden = dict(developer="publish reject decide disable rollback monitor monitor-ack query",
                         reviewer="submit publish reject preview save drafts assist query monitor rollback",
                         operator="submit decide publish save preview compare query assist export drafts",
                         consumer="submit decide publish disable rollback drafts monitor monitor-ack compare queue preview sample")
        for role, actions in forbidden.items():
            key = self.issue(role, role, **(dict(product=PROJECT, scope="D01") if role=="consumer" else {}))
            for action in (actions + " member-save member-revoke members unknown").split():
                self.call(key, action, 403, role="admin")
            self.assertEqual(self.client.get("/v1/products", headers={"Authorization": "Bearer " + key}).status_code, 401)
            self.assertEqual(self.client.post("/console/catalog", json={}, headers={"X-DPR-Console": key}).status_code, 403)

    def test_scoped_consumer_cannot_expand_data_authority(self):
        for grant in (dict(product=PROJECT, scope="D09"), dict(product="missing", scope="D01"), {}):
            self.call("root", "member-save", 400, name="reader", role="consumer", **grant)
        key = self.issue("reader", "consumer", product=PROJECT, scope="D06")
        doc = self.call(key, "catalog")
        self.assertEqual([p["name"] for p in doc["products"]], [PROJECT])
        self.assertEqual(doc["products"][0]["defaults"]["dept"], "D06")
        for text in ("D01", "traffic.station", "SELECT ", "sha256", "query.sql"):
            self.assertNotIn(text, str(doc))
        self.assertEqual(self.call(key, "query", name=PROJECT, parameters=dict(PARAMS, dept="D06"))["data"],
                         {"overdue_count": 0})
        for action in ("query", "monitor-health"):
            self.assertEqual(self.call(key, action, name=PROJECT, parameters=PARAMS), {"status": "FORBIDDEN"})
            self.assertEqual(self.call(key, action, name="traffic.station_daily_volume", parameters={}),
                             {"status": "NOT_FOUND"})
        self.call(key, "query", 400, name=PROJECT, parameters=PARAMS, scenario="late")
        self.call(key, "query", 400, name=PROJECT, parameters=PARAMS, principal={})
        host = Host(self.home)
        host.disable(PROJECT)
        self.assertEqual(self.call(key, "catalog")["products"], [])
        self.assertEqual(self.call(key, "query", name=PROJECT, parameters=PARAMS), {"status": "NOT_FOUND"})

    def test_developer_private_drafts_and_proof_binding(self):
        dev = self.issue("a", "developer")
        other = self.issue("b", "developer")
        ref = self.call(dev, "save", spec=self.spec)
        self.assertEqual(self.call(other, "drafts")["items"], [])
        self.call(other, "open", 400, id=ref["id"])
        self.call(other, "save", 400, spec=self.spec, **ref)
        self.call(other, "discard", 400, **ref)
        self.call(other, "open", 400, id=ref["id"], owner="a")
        proof = self.call(dev, "preview", spec=self.spec)["proof"]
        self.call(other, "submit", 400, spec=self.spec, proof=proof)
        self.call(dev, "submit", 400, spec=self.spec | dict(purpose="edited"), proof=proof)
        self.call("root", "publish", 400, spec=self.spec, proof=proof, reviewed=True)
        self.assertEqual(self.call(dev, "open", id=ref["id"])["revision"], 1)

    def test_return_note_and_exact_private_revision(self):
        dev = self.issue("author", "developer")
        rev = self.issue("review", "reviewer")
        ref = self.call(dev, "save", spec=self.spec)
        proof = self.call(dev, "preview", spec=self.spec)["proof"]
        reply = self.call(dev, "submit", spec=self.spec, proof=proof, draft=ref)
        decision = dict(id=reply["id"], reason="tests")
        self.call(rev, "decide", 400, **decision, note="x" * 241)
        self.call(rev, "decide", **decision, note="请核对过滤条件")
        row = self.call(dev, "queue")["decisions"][0]
        self.assertEqual(row["note"], "请核对过滤条件")
        self.assertEqual(row["draft_id"], ref["id"])
        self.assertEqual(row["draft_revision"], ref["revision"])
        self.assertNotIn("draft_id", self.call(rev, "queue")["decisions"][0])
        other = self.issue("other", "developer")
        self.call(other, "open", 400, id=ref["id"])
        self.call(dev, "save", spec=self.spec, **ref)
        self.call(dev, "submit", 400, spec=self.spec, proof=self.call(dev, "preview", spec=self.spec)["proof"], draft=ref)

    def test_handoff_return_retrial_approval_and_audit(self):
        dev = self.issue("author", "developer")
        rev = self.issue("review", "reviewer")
        id = self.submit(dev)
        self.assertEqual(self.call(self.issue("peer", "developer"), "queue")["pending"], [])
        doc = self.call(rev, "queue")
        self.assertEqual(doc["pending"][0]["author"], "author")
        self.assertEqual(doc["pending"][0]["id"], id)
        self.assertNotIn("SELECT", str(doc))
        candidate = self.call(rev, "candidate", id=id)
        self.assertEqual(candidate["sql"], self.spec["sql"])
        for hidden in ("P01", "proof", "csv", "parameters", dev):
            self.assertNotIn(hidden, str(candidate))
        self.call(rev, "decide", 400, id=id, reviewed=True, spec=self.spec)
        self.call(rev, "decide", 400, id=id, reviewed=False)
        self.call(rev, "decide", id=id, reason="tests")
        self.assertIsNone(Host(self.home).resolve(self.spec["name"]))
        self.assertEqual(self.call(dev, "queue")["decisions"][0]["reason"], "tests")
        self.call(rev, "decide", 400, id=id, reviewed=True)
        next_id = self.submit(dev)
        result = self.call(rev, "decide", id=next_id, reviewed=True)
        self.assertEqual(result["sha256"], candidate["review"]["target"]["sha256"])
        self.restart()
        log = self.call(dev, "queue")["decisions"]
        self.assertEqual([r["decision"] for r in log], ["approved", "returned"])
        self.assertEqual((log[0]["author"], log[0]["reviewer"]), ("author", "review"))
        self.assertNotIn("P01", json.dumps(log))
        self.assertEqual(Host(self.home).resolve(self.spec["name"]).version, "1.0.0")

    def test_concurrent_decisions_and_breaking_change(self):
        dev = self.issue("author", "developer")
        reviewers = [self.issue(name, "reviewer") for name in ("one", "two")]
        id = self.submit(dev)
        def approve(key):
            return self.client.post("/console/decide", json=dict(id=id, reviewed=True),
                                    headers={"X-DPR-Console": key, "Origin": ORIGIN}).status_code
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(approve, reviewers)), [200, 400])
        changed = self.spec | dict(version="1.1.0", sql=self.spec["sql"].replace("overdue_count", "new_count"))
        id = self.submit(dev, changed)
        self.call(reviewers[0], "decide", 400, id=id, reviewed=True)
        self.call(reviewers[0], "decide", id=id, reviewed=True, accept_breaking=True)
        self.assertEqual(len(self.call(dev, "queue")["decisions"]), 2)

    def test_withdraw_reassignment_and_restart_expire_pending(self):
        dev = self.issue("author", "developer")
        rev = self.issue("review", "reviewer")
        id = self.submit(dev)
        self.call(self.issue("peer", "developer"), "withdraw", 400, id=id)
        self.call(dev, "withdraw", id=id)
        self.call(rev, "decide", 400, id=id, reviewed=True)
        id = self.submit(dev)
        new = self.issue("author", "reviewer", revision=1)
        self.call(new, "decide", 400, id=id, reviewed=True)
        self.call(rev, "decide", 400, id=id, reviewed=True)
        id = self.submit(self.issue("other", "developer"))
        self.restart()
        self.assertEqual(self.call(rev, "queue")["pending"], [])
        self.call(rev, "decide", 400, id=id, reviewed=True)

    def test_legacy_schema_keeps_drafts_and_reviews(self):
        ref = self.ws.drafts.save(self.spec)
        self.ws.publish(self.spec, self.ws.preview(self.spec)["proof"], True)
        with closing(sqlite3.connect(self.home / "drafts.sqlite")) as db, db:
            db.execute("ALTER TABLE drafts DROP COLUMN owner")
        with closing(sqlite3.connect(self.home / "catalog.sqlite")) as db, db:
            db.execute("ALTER TABLE studio_reviews DROP COLUMN author")
            db.execute("ALTER TABLE studio_reviews DROP COLUMN reviewer")
        self.restart()
        self.assertEqual(self.call("root", "open", id=ref["id"])["spec"]["name"], self.spec["name"])
        self.assertEqual(self.call("root", "catalog")["decisions"][0]["decision"], "approved")
        dev = self.issue("new", "developer")
        self.assertEqual(self.call(dev, "drafts")["items"], [])
        self.assertEqual(self.call(dev, "queue")["decisions"], [])

    def test_stale_handoff_and_revocation(self):
        dev = self.issue("author", "developer")
        rev = self.issue("review", "reviewer")
        id = self.submit(dev)
        changed = self.spec | dict(version="1.1.0")
        self.ws.publish(changed, self.ws.preview(changed)["proof"], True)
        self.call(rev, "decide", 400, id=id, reviewed=True)
        self.assertEqual(Host(self.home).resolve(changed["name"]).version, "1.1.0")
        self.call("root", "member-revoke", name="author", revision=1)
        self.assertEqual(self.call(rev, "queue")["pending"], [])
        self.call(rev, "decide", 400, id=id, reviewed=True)

    def test_consumer_assignment_follows_host_restrictions(self):
        key = self.issue("reader", "consumer", product=PROJECT, scope="D01")
        config = self.home / "host.json"
        doc = json.loads(config.read_text())
        for principal in doc["identities"].values():
            principal["effectiveDepartments"] = ["D02"]
        config.write_text(json.dumps(doc))
        self.assertFalse(self.call(key, "catalog")["products"])
        self.assertEqual(self.call(key, "query", name=PROJECT, parameters=PARAMS), {"status": "FORBIDDEN"})

    def test_operations_and_consumer_are_separate(self):
        op = self.issue("ops", "operator")
        self.assertNotIn("SELECT ", str(self.call(op, "catalog")))
        error = self.ws.query(PROJECT, dict(PARAMS, dept="D03"))
        self.call(op, "monitor-ack", trace_id=error["trace_id"])
        self.assertEqual(self.call(op, "monitor")["pending"], 0)
        self.call(op, "disable", name=PROJECT, version="1.0.0")
        self.call(op, "rollback", name=PROJECT, version=None)
        self.assertEqual(Host(self.home).resolve(PROJECT).version, "1.0.0")
        self.call("root", "monitor-ack", trace_id=error["trace_id"])
        record = self.call(op, "monitor", trace_id=error["trace_id"])["records"][0]
        self.assertEqual(record["acknowledged_by"], "ops")
        self.assertEqual([row["actor"] for row in self.call(op, "catalog")["history"][:2]], ["ops", "ops"])
        self.call(op, "monitor-ack", 400, trace_id=error["trace_id"], actor="admin")
