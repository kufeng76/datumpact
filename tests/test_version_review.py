import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from dpr.builder import sample
from dpr.console import application
from dpr.host import Host
from dpr.loader import PackageError
from dpr.workspace import Workspace
from tests.test_console import ORIGIN


class VersionReview(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "studio"
        self.ws = Workspace(self.home)
        self.one = sample("station")
        self.name = self.one["name"]
        self.two = self.one | dict(version="1.1.0", purpose="过滤后通行量",
            sql=self.one["sql"].strip() + " AND event_id != 'OMIT'")

    def release(self, spec):
        report = self.ws.preview(spec)
        return self.ws.publish(spec, report["proof"], True)

    def test_first_release_and_history_compare_with_verified_digests(self):
        first = self.ws.preview(self.one, expected=3)
        self.assertIn("review", first)
        self.assertIsNone(first["review"]["base"])
        activated = self.ws.publish(self.one, first["proof"], True, expected=3)
        self.assertEqual(first["review"]["target"]["sha256"], activated["sha256"])
        preview = self.ws.preview(self.two)
        delta = preview["review"]
        self.assertEqual(delta["base"]["sha256"], activated["sha256"])
        self.assertEqual({c["key"] for c in delta["changes"]}, {"sql", "purpose"})
        self.assertFalse(delta["breaking"])
        self.assertNotIn("E001", str(delta))
        second = self.ws.publish(self.two, preview["proof"], True)
        self.assertEqual(second["sha256"], delta["target"]["sha256"])
        restored = Workspace(self.home)
        past = restored.dispatch("compare", dict(name=self.name, before="1.0.0", after="1.1.0"))
        self.assertEqual(past["changes"], delta["changes"])
        self.assertEqual(past["target"]["sha256"], second["sha256"])
        decisions = restored.catalog()["decisions"]
        self.assertEqual([d["decision"] for d in decisions], ["approved", "approved"])
        self.assertEqual(decisions[0]["base_sha"], activated["sha256"])
        self.assertTrue(decisions[1]["metric_checked"])
        self.assertNotIn("OMIT", json.dumps(decisions))

    def test_reject_revokes_proof_and_cannot_publish_without_retrial(self):
        self.release(self.one)
        report = self.ws.preview(self.two)
        body = dict(spec=self.two, proof=report["proof"])
        self.ws.dispatch("reject", body | dict(reason="semantics"))
        with self.assertRaises(PackageError):
            self.ws.publish(**body, reviewed=True)
        with self.assertRaises(PackageError):
            self.ws.dispatch("reject", body | dict(reason="semantics"))
        self.assertEqual(Host(self.home).resolve(self.name).version, "1.0.0")
        self.assertEqual(len(self.ws.catalog()["versions"]), 3)
        self.assertEqual(self.ws.catalog()["decisions"][0]["reason"], "semantics")
        self.release(self.two)

    def test_breaking_output_requires_explicit_acknowledgement(self):
        self.release(self.one)
        changed = self.two | dict(sql=self.two["sql"].replace("vehicle_count", "different_count"))
        report = self.ws.preview(changed)
        with self.assertRaises(PackageError):
            self.ws.publish(changed, report["proof"], True)
        self.assertTrue(report["review"]["breaking"])
        self.assertIn("output", [c["key"] for c in report["review"]["changes"]])
        self.ws.publish(changed, report["proof"], True, accept_breaking=True)
        self.assertTrue(self.ws.catalog()["decisions"][0]["breaking"])
        with self.assertRaises(PackageError):
            Host(self.home).rollback(self.name)

    def test_disabled_product_still_has_a_baseline_and_cannot_switch_grants(self):
        self.release(self.one)
        self.ws.change("disable", self.name, "1.0.0")
        changed = sample("project") | dict(name=self.name, version="2.0.0")
        preview = self.ws.preview(changed)
        self.assertIsNone(preview["proof"])
        self.assertEqual(preview["review"]["base"]["version"], "1.0.0")
        self.assertEqual(preview["review"]["blocked"], "authorization")
        keys = {c["key"] for c in preview["review"]["changes"]}
        self.assertTrue({"request", "authorization", "source", "quality", "manifest"} <= keys)
        self.assertEqual(self.ws.preview(self.one)["review"]["blocked"], "version")

    def test_compare_checks_owner_integrity_and_admin_boundary(self):
        self.release(self.one)
        self.release(self.two)
        req = dict(name=self.name, before="1.0.0", after="1.1.0")
        client = TestClient(application(self.ws, "admin", ORIGIN), base_url=ORIGIN)
        headers = {"Origin": ORIGIN, "X-DPR-Console": self.ws.token}
        for action in ("compare", "reject"):
            self.assertEqual(client.post("/console/"+action, headers=headers, json=req).status_code, 403)
        headers["X-DPR-Console"] = "admin"
        for changes in [dict(before="1.1.0"), dict(after="not-found"), dict(name="project.overdue_count")]:
            r = client.post("/console/compare", headers=headers, json=req | changes)
            self.assertEqual(r.status_code, 400)
            self.assertNotIn("data", r.json())
        with Host(self.home).catalog.connect(True) as db:
            db.execute("UPDATE packages SET artifact=? WHERE name=? AND version='1.0.0'", (b"{}", self.name))
        with self.assertRaises(PackageError):
            self.ws.dispatch("compare", req)

    def test_invalid_rejection_and_failed_publish_do_not_write_decision(self):
        preview = self.ws.preview(self.one)
        body = dict(spec=self.one, proof=preview["proof"])
        with self.assertRaises(PackageError):
            self.ws.dispatch("reject", body | dict(reason="private business detail"))
        with patch.object(Host, "trial", return_value={"status": "CHECK_FAILED"}):
            with self.assertRaises(PackageError):
                self.ws.publish(**body, reviewed=True)
        self.assertEqual(self.ws.catalog()["decisions"], [])

    def test_final_business_check_is_transactional(self):
        body = dict(spec=self.one, proof=self.ws.preview(self.one, expected=3)["proof"], expected=3)
        with patch.object(Host, "trial", return_value=dict(status="OK", data={"vehicle_count": 1})):
            with self.assertRaisesRegex(PackageError, "业务预期"):
                self.ws.publish(**body, reviewed=True)
        self.assertFalse(self.ws.catalog()["decisions"])
        self.assertIsNone(Host(self.home).resolve(self.name))
        self.ws.publish(**body, reviewed=True)

    def test_rollback_restores_comparison_base_and_invalidates_pending_proof(self):
        self.release(self.one)
        self.release(self.two)
        third = self.two | dict(version="1.2.0")
        stale = self.ws.preview(third)
        self.ws.change("rollback", self.name, "1.1.0")
        self.assertEqual(self.ws.preview(third)["review"]["base"]["version"], "1.0.0")
        with self.assertRaises(PackageError):
            self.ws.publish(third, stale["proof"], True)

    def test_dangling_disabled_baseline_is_not_a_first_release(self):
        self.release(self.one)
        self.ws.change("disable", self.name, "1.0.0")
        with Host(self.home).catalog.connect(True) as db:
            db.execute("UPDATE changes SET sha256='missing' WHERE name=? AND action='activate'", (self.name,))
        with self.assertRaises(PackageError):
            self.ws.preview(self.two)
