import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from dpr.builder import build
from dpr.console import application, Workspace
from dpr.loader import compile_package
from tests.test_authoring import DDL
from tests.test_console import ORIGIN

INPUT = dict(ddl=DDL, profile="station", request="按 received_on 和 warehouse 统计 phase 为 OK 的记录数")
INTENT = dict(day="received_on", scope="warehouse", unique="receipt_id", metric="accepted",
              filters=[dict(column="phase", op="eq", value="OK")])


class Stub:
    def __init__(self):
        self.calls = []
        self.output = INTENT

    def generate(self, request, table, columns):
        self.calls.append((request, table, columns))
        if isinstance(self.output, Exception):
            raise self.output
        return self.output


class Assistant(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        with patch.dict("os.environ", {"DPR_OLLAMA_MODEL": ""}):
            self.workspace = Workspace(Path(work.name) / "console")
        self.client = TestClient(application(self.workspace, "admin", ORIGIN), base_url=ORIGIN)
        self.headers = {"Origin": ORIGIN, "X-DPR-Console": "admin"}

    def ask(self, code=200, **changes):
        reply = self.client.post("/console/assist", headers=self.headers,
                                 json=INPUT | dict(provider="model") | changes)
        self.assertEqual(reply.status_code, code, reply.text[:100])
        if code != 200:
            self.assertEqual(set(reply.json()), {"error"})
            self.assertNotIn("SECRET", reply.text)
        return reply.json()

    def test_offline_never_calls_model_and_refuses_unknown_meaning(self):
        stub = self.workspace.provider = Stub()
        proposal = self.ask(provider="rules")
        self.assertIn("phase = 'OK'", proposal["spec"]["sql"])
        self.assertEqual(compile_package(proposal["files"]).status, "draft")
        self.ask(provider="rules", request="按天求和", code=400)
        self.assertFalse(stub.calls)

    def test_model_only_proposes_a_structured_unconfirmed_draft(self):
        stub = self.workspace.provider = Stub()
        proposal = self.ask()
        self.assertEqual(stub.calls, [(INPUT["request"], "receipts", {
            "received_on": "DATE", "warehouse": "TEXT", "receipt_id": "INTEGER", "phase": "TEXT"})])
        self.assertEqual(set(proposal), {"spec", "files"})
        spec = proposal["spec"]
        self.assertFalse(spec["confirmed"] or spec["manifest"] or spec["csv"])
        self.assertEqual(compile_package(proposal["files"]).status, "draft")
        self.assertEqual(self.workspace.drafts.list()["items"], [])
        self.assertEqual(len(self.workspace.catalog()["products"]), 2)
        self.assertEqual(build(spec | dict(confirmed=True, day="2026-12-16", scope="S001",
            csv="received_on,warehouse,receipt_id,phase\n2026-12-16,S001,1,OK\n2026-12-16,S001,2,HOLD",
            manifest="received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,2")).preview()["data"],
            {"accepted": 1})

    def test_malicious_and_malformed_model_answers(self):
        stub = self.workspace.provider = Stub()
        for change in [dict(sql="DELETE FROM x"), dict(role="admin"), dict(day="phase"),
                       dict(scope="missing"), dict(unique="warehouse"), dict(metric="1; DROP TABLE"),
                       dict(filters=[dict(column="phase", op="eq", value="' OR 1=1 --")]),
                       dict(filters=[dict(column="phase", op="before_day", value="")]),
                       dict(filters=[dict(column="warehouse", op="eq", value="SECRET")]),
                       dict(filters="wrong"), dict(confirmed=True), dict(manifest="SECRET")]:
            with self.subTest(change=change):
                stub.output = INTENT | change
                self.ask(code=400)
        stub.output = TimeoutError("SECRET")
        self.ask(code=400)

    def test_no_implicit_model_or_user_selected_endpoint(self):
        self.assertIsNone(getattr(self.workspace, "provider", None))
        self.ask(code=400)
        stub = self.workspace.provider = Stub()
        for changes in [dict(provider="remote"), dict(endpoint="http://other"), dict(csv="SECRET"),
                        dict(ddl="drop table receipts"), dict(request=" "), dict(request="x"*1025),
                        dict(profile="root")]:
            self.ask(code=400, **changes)
        self.assertFalse(stub.calls)

    def test_local_adapter_is_fixed_and_does_not_disclose_private_context(self):
        from dpr import assistant
        answer = {"message": {"content": json.dumps(INTENT)}, "done": True}
        with patch.object(assistant, "HTTPConnection") as factory:
            conn = factory.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(answer).encode()
            self.workspace.provider = assistant.Ollama("local:1")
            self.ask()
            self.assertEqual(factory.call_args.args[:2], ("127.0.0.1", 11434))
            self.assertEqual(conn.request.call_args.args[:2], ("POST", "/api/chat"))
            self.assertNotIn(self.workspace.token, str(conn.request.call_args))
            response.read.return_value = b'{"message":"SECRET"}'
            self.ask(code=400)
            response.status = 302
            self.ask(code=400)
            self.assertEqual(conn.close.call_count, 3)
