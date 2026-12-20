import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import subprocess
import sys
import unittest

from tools import client


class Client(unittest.TestCase):
    def test_strict_delivery(self):
        row = dict(product=client.PRODUCT, version="1.0.0", status="OK", data={"overdue_count": 0})
        self.assertEqual(client.decision(row, "1.0.0"), 0)
        for change in [dict(status="FORBIDDEN"), dict(status="UNKNOWN"), dict(data={}),
                       dict(version="2"), dict(product="other"), dict(data=None),
                       *[dict(data={"overdue_count": v}) for v in (False, -1, 0.0, None)]]:
            with self.assertRaises(ValueError):
                client.decision(row | change, "1.0.0")
        for broken in [{}, dict(status="OK"), dict(row, status="NOT_READY", data=None)]:
            with self.assertRaises(ValueError):
                client.decision(broken, "1.0.0")
        failure = dict(row, status="NOT_READY")
        del failure["data"]
        self.assertIsNone(client.decision(failure, "1.0.0"))
        self.assertIsNone(client.total([0, None]))
        self.assertEqual(client.total([0, 0]), 0)
        with self.assertRaises(ValueError):
            client.http_body(503, row)
        with self.assertRaises(ValueError):
            client.mcp_body(SimpleNamespace(isError=True, structuredContent=row))
        self.assertEqual(client.mcp_body(SimpleNamespace(isError=False, structuredContent=row)), row)

    def test_outside_checkout(self):
        with TemporaryDirectory() as tmp:
            for protocol in ("rest", "mcp"):
                out = subprocess.check_output([sys.executable, client.__file__, protocol],
                                              cwd=tmp, text=True, timeout=35)
                self.assertIn("limitations", out)
                rows = [json.loads(line) for line in out.splitlines()]
                self.assertEqual([r["status"] for r in rows[1:-1]],
                                 ["OK", "NOT_READY", "CHECK_FAILED", "OK"])
                self.assertEqual(rows[1]["data"], {"overdue_count": 0})
                self.assertNotIn("data", rows[2])
                self.assertNotIn("data", rows[3])
                self.assertEqual(rows[-1], {"D06 + D04": "pending"})
                self.assertNotIn("Bearer", out)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_guides_use_same_launch_contract(self):
        import re
        import tomllib
        for suffix in ("", ".zh-CN"):
            doc = (Path(__file__).parents[1] / f"docs/clients{suffix}.md").read_text()
            generic, wheel, opencode = [json.loads(x) for x in re.findall(r"```json\n(.*?)```", doc, re.S)]
            codex = tomllib.loads(re.search(r"```toml\n(.*?)```", doc, re.S)[1])["mcp_servers"]["datumpact"]
            self.assertEqual(generic["args"], ["-m", "dpr", "mcp", "--demo"])
            self.assertEqual(wheel["args"], ["mcp", "--demo"])
            self.assertTrue(wheel["command"].endswith("/datumpact-runtime"))
            for key in generic:
                self.assertEqual(generic[key], codex[key])
            self.assertEqual(opencode["mcp"]["datumpact"]["command"], [generic["command"], *generic["args"]])
            self.assertEqual(opencode["mcp"]["datumpact"]["environment"], generic["env"])

    def test_no_total_after_failure_or_access_denial(self):
        import asyncio
        from contextlib import redirect_stdout
        from io import StringIO

        for failure in (TimeoutError(), ValueError(), "FORBIDDEN"):
            calls = []
            product = dict(product=client.PRODUCT, version="1.0.0")

            async def call(tool, **args):
                if tool == "search_products":
                    return dict(status="OK", products=[product])
                if tool == "describe_product":
                    return dict(product, status="OK", description=dict(limitations="test"),
                                requestSchema=dict(required=["day", "dept"]), output=dict(overdue_count={}))
                calls.append(args["parameters"]["dept"])
                if len(calls) == 1:
                    return dict(product, status="OK", data=dict(overdue_count=0))
                if isinstance(failure, Exception):
                    raise failure
                return dict(product, status=failure)

            with redirect_stdout(StringIO()) as out:
                if isinstance(failure, Exception):
                    with self.assertRaises(type(failure)):
                        asyncio.run(client.report(call))
                    self.assertNotIn("D06 + D04", out.getvalue())
                else:
                    asyncio.run(client.report(call))
                    self.assertIn("pending", out.getvalue())
            self.assertEqual(calls, ["D06", "D04"])

    def test_mcp_errors_and_ambiguous_json_never_deliver(self):
        from dpr.cli import verify
        valid = dict(status="OK", data={"overdue_count": 0})
        text = [SimpleNamespace(text=json.dumps(valid))]
        for read in (client.mcp_body, verify.mcp_body):
            for failed, structured, content in [
                (True, valid, text), (False, None, []), (False, None, text * 2),
                (False, None, [SimpleNamespace(text='{"status":"NOT_READY","status":"OK"}')]),
                (False, [], text),
            ]:
                with self.assertRaises(ValueError):
                    read(SimpleNamespace(isError=failed, structuredContent=structured, content=content))
            for structured in (None, valid):
                self.assertEqual(read(SimpleNamespace(isError=False, structuredContent=structured,
                                                      content=text)), valid)
            blocked = {"status": "NOT_READY"}
            self.assertEqual(read(SimpleNamespace(isError=False, structuredContent=blocked,
                                                  content=text)), blocked)

    def test_failure_cannot_override_request_or_print_untrusted_fields(self):
        import asyncio
        from contextlib import redirect_stdout
        from io import StringIO

        product = dict(product=client.PRODUCT, version="1.0.0")

        async def call(tool, **args):
            if tool == "search_products":
                return dict(status="OK", products=[product])
            if tool == "describe_product":
                return dict(product, status="OK", description=dict(limitations="test"),
                            requestSchema=dict(required=["day", "dept"]), output=dict(overdue_count={}))
            return dict(product, status="FORBIDDEN", dept="other", overdue_count=42, debug="private")

        with redirect_stdout(StringIO()) as out:
            asyncio.run(client.report(call))
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual(rows[1], dict(product, status="FORBIDDEN", dept="D06"))
        self.assertEqual(rows[-1], {"D06 + D04": "pending"})

    def test_local_bearer_never_follows_redirects(self):
        from dpr.cli import verify
        from urllib.request import Request
        for handler in (client.NoRedirect, verify.NoRedirect):
            req = Request("http://127.0.0.1:8000/", headers={"Authorization": "Bearer example"})
            with self.assertRaises(ValueError):
                handler().redirect_request(req, None, 302, "", {}, "http://127.0.0.1:8001/")
