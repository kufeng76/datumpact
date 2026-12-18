from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import unittest

from starlette.testclient import TestClient

from dpr.builder import sample
from dpr.console import application, Workspace
from tests.test_authoring import DDL, SQL
from tests.test_console import ORIGIN


class Studio(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name) / "studio"
        self.workspace = Workspace(self.home)
        self.client = TestClient(application(self.workspace, "admin", ORIGIN), base_url=ORIGIN)
        self.headers = {"Origin": ORIGIN, "X-DPR-Console": "admin"}

    def call(self, action, code=200, **body):
        response = self.client.post("/console/" + action, headers=self.headers, json=body)
        self.assertEqual(response.status_code, code, response.text[:120])
        return response.json()

    def test_unfinished_draft_survives_restart_without_samples_or_confirmation(self):
        spec = sample("project") | dict(sql="SELECT unfinished", csv="PRIVATE_ROWS", manifest="SECRET_BATCH")
        ref = self.call("save", spec=spec)
        self.assertEqual(ref["revision"], 1)
        restored = Workspace(self.home)
        self.assertEqual(len(restored.catalog()["products"]), 2)
        doc = restored.dispatch("open", dict(id=ref["id"]))
        self.assertEqual(doc["spec"], spec | dict(confirmed=False, csv="", manifest=""))
        self.assertNotIn("PRIVATE_ROWS", str(doc))
        self.assertNotIn("SECRET_BATCH", str(doc))
        self.assertNotIn("proof", doc)
        self.assertEqual(restored.service.call(restored.token, "describe", spec["name"])["status"], "NOT_FOUND")
        self.assertEqual(self.call("drafts")["items"][0]["name"], spec["name"])
        self.assertNotIn("sql", self.call("drafts")["items"][0])

    def test_draft_zip_before_evidence_is_strictly_draft(self):
        request = dict(sql=SQL, ddl=DDL, profile="station", name="stock.receipts")
        proposal = self.call("propose", **request)
        reply = self.client.post("/console/draft-zip", headers=self.headers, json=request)
        self.assertEqual(reply.status_code, 200)
        with ZipFile(BytesIO(reply.content)) as archive:
            self.assertEqual({k: archive.read(k).decode() for k in archive.namelist()}, proposal["files"])
            self.assertIn(b"status: draft", archive.read("product.odps.yaml"))
        self.call("draft-zip", code=400, **request, active=True)
        self.call("draft-zip", code=400, **request, manifest="INJECTED")

    def test_conflict_on_update_delete_and_stale_open(self):
        spec = self.call("propose", sql=SQL, ddl=DDL, profile="station")["spec"]
        ref = self.call("save", spec=spec)
        spec["purpose"] = "核验入库"
        updated = self.call("save", spec=spec, **ref)
        self.assertEqual(updated["revision"], 2)
        self.call("save", code=400, spec=spec, **ref)
        self.call("discard", code=400, **ref)
        self.assertEqual(self.call("open", id=ref["id"])["spec"]["purpose"], spec["purpose"])
        self.call("discard", **updated)
        self.call("open", code=400, id=ref["id"])
        self.call("save", code=400, spec=spec, **updated)
        self.assertEqual(self.call("drafts")["items"], [])

    def test_admin_only_strict_form_and_no_paths(self):
        spec = sample("station")
        self.call("save", code=400, spec=spec | dict(proof="x"))
        self.call("save", code=400, spec=spec | dict(sql="x"*8193))
        self.call("save", code=400, spec=spec, id="../../file", revision=1)
        for action in ["propose", "drafts", "save", "open", "discard", "assist"]:
            response = self.client.post("/console/" + action, json={},
                                        headers=self.headers | {"X-DPR-Console": self.workspace.token})
            self.assertEqual(response.status_code, 403)
