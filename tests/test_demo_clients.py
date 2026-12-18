"""Exercise the same entry points an external client starts, from outside the checkout."""
import asyncio
import json
import os
from pathlib import Path
import secrets
import selectors
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SRC = Path(__file__).resolve().parents[1] / "src"
DAY = "2026-12-16"


class DemoClients(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = Path(folder.name)
        self.env = dict(os.environ, PYTHONPATH=str(SRC), TMPDIR=folder.name)
        self.env.pop("DPR_TOKEN", None)

    def test_explicit_home_and_missing_rest_token_fail_closed(self):
        for args in (["--home", "persistent", "mcp", "--demo"],
                     ["--home", "persistent", "serve", "--demo"], ["serve", "--demo"]):
            with self.subTest(args=args):
                proc = subprocess.run([sys.executable, "-m", "dpr", *args], cwd=self.cwd,
                                      env=self.env, capture_output=True, text=True, timeout=10)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("--demo cannot be combined with --home" if "--home" in args
                              else "DPR_TOKEN", proc.stderr)
                self.assertEqual(proc.stdout, "")
        self.assertEqual(list(self.cwd.iterdir()), [])

    def test_mcp_without_configuration(self):
        async def exercise():
            server = StdioServerParameters(command=sys.executable, args=["-m", "dpr", "mcp", "--demo"],
                                           cwd=self.cwd, env=self.env)
            async with stdio_client(server) as streams, ClientSession(*streams) as client:
                await client.initialize()

                async def call(tool, **args):
                    reply = await client.call_tool(tool, args)
                    self.assertFalse(reply.isError)
                    result = json.loads(reply.content[0].text)
                    self.assertEqual(reply.structuredContent, result)
                    if tool == "describe_product":
                        self.assertIn("延期", reply.content[0].text)
                    self.assertEqual(result["mode"], "Demo")
                    return result

                definitions = {tool.name: tool for tool in (await client.list_tools()).tools}
                search = definitions["search_products"].inputSchema
                self.assertNotIn("q", search["required"])
                self.assertIn("substring", search["properties"]["q"]["description"])
                self.assertIn("NOT_READY", definitions["query_product"].description)
                products = (await call("search_products"))["products"]
                self.assertEqual(len(products), 2)
                hit, = (await call("search_products", q="延期"))["products"]
                key = dict(product_id=hit["product"])
                detail = await call("describe_product", **key)
                self.assertIn("limitations", detail["description"])
                self.assertCountEqual(detail["requestSchema"]["required"], ["day", "dept"])
                for dept, status in [("D06", "OK"), ("D04", "NOT_READY"), ("D03", "CHECK_FAILED")]:
                    args = dict(**key, parameters=dict(day=DAY, dept=dept))
                    result = await call("query_product", **args)
                    self.assertEqual(result["status"], status)
                    if dept == "D06":
                        self.assertEqual(result["data"], {"overdue_count": 0})
                    else:
                        self.assertNotIn("data", result)
                    health = await call("check_health", **args)
                    self.assertEqual(health["observation"], status)
                    self.assertNotIn("data", health)

        asyncio.run(asyncio.wait_for(exercise(), timeout=25))
        self.assertFalse((self.cwd / "var").exists())
        self.assertFalse(list(self.cwd.glob("datumpact-*")))

    def test_rest_demo_requires_bearer_and_checks_scope(self):
        token = secrets.token_urlsafe()
        with subprocess.Popen([sys.executable, "-m", "dpr", "serve", "--demo", "--port", "0"],
                              cwd=self.cwd, env=dict(self.env, DPR_TOKEN=token),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
            try:
                with selectors.DefaultSelector() as sel:
                    sel.register(proc.stdout, selectors.EVENT_READ)
                    self.assertTrue(sel.select(10))
                line = proc.stdout.readline()
                self.assertNotIn(token, line)
                url = json.loads(line)["url"]
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                for auth, station, code in [("", "S001", 401), (token, "S001", 200), (token, "S009", 403)]:
                    request = Request(url + "/v1/products/traffic.station_daily_volume/query",
                                      headers={"Authorization": "Bearer " + auth, "Content-Type": "application/json"},
                                      data=json.dumps(dict(station_id=station, pass_date=DAY)).encode())
                    try:
                        response = build_opener(ProxyHandler({})).open(request, timeout=5)
                    except HTTPError as exc:
                        response = exc
                    with response:
                        result = json.load(response)
                        self.assertEqual(response.status, code)
                        self.assertEqual(result["mode"], "Demo")
                        if code == 200:
                            self.assertEqual(result["data"], {"vehicle_count": 3})
                        else:
                            self.assertNotIn("data", result)
            finally:
                if proc.poll() is None:
                    proc.send_signal(signal.SIGINT)
                output, errors = proc.communicate(timeout=10)
                self.assertNotIn(token, output + errors)
                self.assertNotIn("Traceback", errors)
                self.assertEqual(proc.returncode, 0, errors)
        self.assertEqual(list(self.cwd.iterdir()), [])
