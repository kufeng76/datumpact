from io import BytesIO
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from starlette.testclient import TestClient

from dpr.builder import sample
from dpr.console import Workspace, application
from dpr.host import Host
from dpr.loader import PackageError

ORIGIN = "http://127.0.0.1:8810"
PROJECT = "project.overdue_count"
PARAMS = dict(day="2026-12-16", dept="D01")


class Console(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name) / "studio"
        self.workspace = Workspace(self.home)
        self.key = secrets.token_urlsafe()
        self.client = TestClient(application(self.workspace, self.key, ORIGIN), base_url=ORIGIN)
        self.headers = {"Origin": ORIGIN, "X-DPR-Console": self.key}

    def call(self, action, code=200, **body):
        response = self.client.post("/console/" + action, headers=self.headers, json=body)
        self.assertEqual(response.status_code, code, response.text[:256])
        return response.json()

    def test_consumer_token_foreign_origin_and_host_cannot_administer(self):
        for override in [{"Origin": "https://invalid.example"}, {"Host": "other.local"},
                         {"X-DPR-Console": self.workspace.token}, {"X-DPR-Console": ""}]:
            response = self.client.post("/console/catalog", headers=self.headers | override, json={})
            self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/host.json").status_code, 404)
        self.assertEqual(self.client.get("/v1/products").status_code, 401)
        self.assertNotIn(self.workspace.token, str(self.call("catalog")))
        self.call("query", name=PROJECT, parameters=PARAMS, principal={"roles": []}, code=400)

    def test_fault_isolation_and_executed_evidence(self):
        for scenario, status in [("normal", "OK"), ("late", "NOT_READY"), ("missing", "NOT_READY"),
                                 ("mismatch", "CHECK_FAILED"), ("normal", "OK")]:
            result = self.call("query", name=PROJECT, parameters=PARAMS, scenario=scenario)
            self.assertEqual(result["status"], status)
            self.assertEqual("data" in result, status == "OK")
            self.assertEqual(result["checks"][0]["id"], "manifest")
            if status == "NOT_READY":
                self.assertEqual(len(result["checks"]), 1)
            if status == "CHECK_FAILED":
                self.assertEqual(result["checks"][-1]["id"], "reconcile")
            if status == "OK":
                self.assertEqual(result["data"], {"overdue_count": 2})
        denied = self.call("query", name=PROJECT, parameters=dict(PARAMS, dept="D09"), scenario="missing")
        self.assertEqual(denied["status"], "FORBIDDEN")
        self.assertFalse(denied["checks"])

    def test_publish_reviewed_snapshot_rollback_and_restart(self):
        spec = sample("station")
        name = spec["name"]
        self.assertEqual(len(self.call("catalog")["products"]), 2)
        preview = self.call("preview", spec=spec)
        self.assertEqual(preview["result"]["data"], {"vehicle_count": 3})
        self.assertEqual(len(self.call("catalog")["products"]), 2)
        response = self.client.post("/console/export", headers=self.headers, json=dict(spec=spec))
        with ZipFile(BytesIO(response.content)) as archive:
            self.assertIn(b"status: draft", archive.read("product.odps.yaml"))
        self.call("publish", spec=spec, reviewed=True, proof="wrong", code=400)
        self.call("publish", spec=spec | {"purpose": "changed"}, reviewed=True, proof=preview["proof"], code=400)
        self.call("publish", spec=spec, reviewed=False, proof=preview["proof"], code=400)
        self.call("publish", spec=spec, reviewed=True, proof=preview["proof"])
        params = dict(pass_date=spec["day"], station_id=spec["scope"])
        self.call("query", name=name, parameters=params, scenario="late", code=400)
        v2 = spec | {"version": "1.1.0", "sql": spec["sql"].strip() + " AND event_id != 'E001'"}
        for changed, code in [(v2 | {"version": spec["version"]}, 400), (v2, 200)]:
            proof = self.call("preview", spec=changed)["proof"]
            self.call("publish", spec=changed, reviewed=True, proof=proof, code=code)
        self.assertEqual(self.call("query", name=name, parameters=params)["data"], {"vehicle_count": 2})
        self.call("rollback", name=name, version="1.1.0")
        restored = Workspace(self.home)
        self.assertEqual(restored.service.call(restored.token, "query", name, params)["data"], {"vehicle_count": 3})
        self.call("disable", name=name, version="1.0.0")
        self.assertEqual(restored.service.call(restored.token, "query", name, params)["status"], "NOT_FOUND")

    def test_failed_final_trial_rolls_back_staging_and_allows_retry(self):
        spec = sample("project")
        proof = self.call("preview", spec=spec)["proof"]
        with patch.object(Host, "trial", return_value={"status": "CHECK_FAILED"}):
            self.call("publish", spec=spec, reviewed=True, proof=proof, code=400)
        self.assertEqual(len(self.call("catalog")["versions"]), 2)
        self.call("publish", spec=spec, reviewed=True, proof=proof)
        self.assertEqual(len(self.call("catalog")["versions"]), 3)

    def test_preview_expires_when_another_tab_publishes(self):
        spec = sample("station")
        self.assertFalse(self.call("sample", profile="station")["confirmed"])
        other = spec | {"version": "1.1.0"}
        stale = self.call("preview", spec=other)["proof"]
        proof = self.call("preview", spec=spec)["proof"]
        self.call("publish", spec=spec, reviewed=True, proof=proof)
        self.call("publish", spec=other, reviewed=True, proof=stale, code=400)
        self.assertEqual(self.call("query", name=spec["name"], parameters={
            "station_id": spec["scope"], "pass_date": spec["day"]})["data"], {"vehicle_count": 3})

    def test_unknown_manifest_no_publish_and_no_arbitrary_workspace(self):
        spec = sample("project") | {"manifest": ""}
        self.assertIsNone(self.call("preview", spec=spec)["proof"])
        self.call("publish", spec=spec, proof="", reviewed=True, code=400)
        with self.assertRaises(PackageError):
            Workspace(self.home.parent)
