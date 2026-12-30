import hashlib
import json
import os
from pathlib import Path
import secrets
import selectors
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

from tests.test_deploy import LocalTest, NAME, PARAMS, WHO

ROOT = Path(__file__).resolve().parents[1]
BASE = "/v1/products"
PRODUCT = BASE + "/" + NAME


class Transport(LocalTest):
    def setUp(self):
        super().setUp()
        self.token = secrets.token_urlsafe()
        self.other = secrets.token_urlsafe()
        self.config["identities"] = {
            hashlib.sha256(self.token.encode()).hexdigest(): dict(WHO, effectiveStations=["S001", "S005"]),
            hashlib.sha256(self.other.encode()).hexdigest(): dict(WHO, roles=[])}
        self.configure()
        self.deploy()
        self.env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), DPR_TOKEN=self.token)
        self.args = [sys.executable, "-m", "dpr", "--home", str(self.home)]
        self.start()

    def start(self):
        proc = subprocess.Popen(self.args + ["serve", "--port", "0"], env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, proc)
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ)
            self.assertTrue(sel.select(10), "REST startup timeout")
        line = proc.stdout.readline()
        self.assertTrue(line, proc.stderr.read() if not line else "")
        self.url = json.loads(line)["url"]
        self.assertTrue(self.url.startswith("http://127.0.0.1:"))

    def stop(self, proc):
        proc.terminate()
        _, err = proc.communicate(timeout=10)
        self.assertNotIn(self.token, err)
        self.assertNotIn("S001", err)

    def request(self, route, params=None, token=None, code=200):
        headers = {"Authorization": "Bearer " + (self.token if token is None else token),
                   "Content-Type": "application/json"}
        body = json.dumps(params).encode() if params is not None else None
        req = Request(self.url + route, data=body, headers=headers)
        try:
            response = build_opener(ProxyHandler({})).open(req, timeout=5)
        except HTTPError as exc:
            response = exc
        with response:
            result = json.load(response)
            self.assertEqual(response.status, code, result)
            if code != 200:
                self.assertNotIn("data", result)
            return result


class Rest(Transport):
    def test_authorized_discovery(self):
        self.assertEqual(self.request(BASE, token="bad", code=401)["status"], "UNAUTHENTICATED")
        self.assertEqual(self.request(BASE, token=self.other)["products"], [])
        self.assertEqual(self.request(PRODUCT, token=self.other, code=404),
                         self.request(BASE + "/missing", code=404))
        self.assertEqual(self.request(BASE + "?q=traffic")["products"][0]["product"], NAME)
        self.assertEqual(self.request(BASE + "?q=absent")["products"], [])
        for query in ("?q=traffic&q=project", "?q=traffic&extra=1"):
            rejected = self.request(BASE + query, code=400)
            self.assertEqual(rejected["status"], "INVALID_ARGUMENT")
            self.assertNotIn("products", rejected)
            self.assertNotIn("data", rejected)
        self.assertEqual(self.request(BASE)["products"][0]["product"], NAME)
        detail = self.request(PRODUCT)
        self.assertIn("input", detail["lineage"])
        self.assertIn("limitations", detail["description"])
        self.assertNotIn("SELECT", str(detail))
        self.assertNotIn("events.sqlite", str(detail))

    def test_query_and_rejections(self):
        self.assertEqual(self.request(PRODUCT + "/query", PARAMS)["data"], {"vehicle_count": 3})
        for extra, code, status in [({"station_id": "S009"}, 403, "FORBIDDEN"),
                                    ({"station_id": "S005"}, 409, "NOT_READY"),
                                    ({"principal": WHO}, 400, "INVALID_ARGUMENT")]:
            self.assertEqual(self.request(PRODUCT + "/query", PARAMS | extra, code=code)["status"], status)
        self.request(PRODUCT + "/health?station_id=S009&pass_date=2026-12-16", code=403)
        self.request(PRODUCT + "/health?station_id=S001&station_id=S009&pass_date=2026-12-16", code=400)
        self.host.disable(NAME)
        self.request(PRODUCT + "/query", PARAMS, code=404)


class Protocols(Transport):
    def test_real_mcp_session_matches_http(self):
        import asyncio
        asyncio.run(self.compare())

    async def compare(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        server = StdioServerParameters(command=self.args[0], args=self.args[1:] + ["mcp"],
                                       env={"PYTHONPATH": self.env["PYTHONPATH"], "DPR_TOKEN": self.token})
        async with stdio_client(server) as streams, ClientSession(*streams) as client:
            await client.initialize()
            names = {tool.name for tool in (await client.list_tools()).tools}
            self.assertEqual(names, {"search_products", "describe_product", "check_health", "query_product"})

            async def call(name, **args):
                result = await client.call_tool(name, args)
                self.assertFalse(result.isError, result.content)
                return json.loads(result.content[0].text)

            self.assertEqual(await call("search_products", q="traffic"), self.request(BASE + "?q=traffic"))
            self.assertEqual(await call("describe_product", product_id=NAME), self.request(PRODUCT))
            for scope, code in [("S001", 200), ("S005", 409), ("S009", 403)]:
                params = dict(PARAMS, station_id=scope)
                http = self.request(PRODUCT + "/query", params, code=code)
                rpc = await call("query_product", product_id=NAME, parameters=params)
                for result in (http, rpc):
                    result.pop("trace_id")
                    result.pop("duration_ms")
                self.assertEqual(http, rpc)
                self.assertEqual(await call("check_health", product_id=NAME, parameters=params),
                                 self.request(PRODUCT + "/health?pass_date=2026-12-16&station_id=" + scope,
                                              code=403 if code == 403 else 200))
            bad = await call("query_product", product_id=NAME, parameters=PARAMS, principal=WHO)
            self.assertEqual(bad, {"status": "INVALID_ARGUMENT"})


class Observations(Transport):
    def test_health_not_a_cache_trace_redaction_and_restart(self):
        health = PRODUCT + "/health?pass_date=2026-12-16&station_id="
        self.assertEqual(self.request(health + "S001")["observation"], "UNKNOWN")
        ok = self.request(PRODUCT + "/query", PARAMS)
        self.assertEqual(self.request(health + "S001")["observation"], "OK")
        self.assertEqual(self.request(health + "S005")["observation"], "UNKNOWN")
        self.write("DELETE FROM station_manifest WHERE station_id='S001';")
        self.assertEqual(self.request(health + "S001")["observation"], "OK")
        result = self.request(PRODUCT + "/query", PARAMS, code=409)
        self.start()
        observation = self.request(health + "S001")
        self.assertEqual(observation["observation"], "NOT_READY")
        self.assertTrue(observation["observed_at"])
        self.assertNotIn("data", observation)
        for query in (ok, result):
            proc = subprocess.run(self.args + ["trace", query["trace_id"]], env=self.env,
                                  capture_output=True, text=True, check=True)
            trace = json.loads(proc.stdout)
            for field in ("product", "version", "status", "stage", "duration_ms", "trace_id"):
                self.assertEqual(trace[field], query[field])
            for forbidden in ("data", "S001", self.token, "vehicle_pass", "SELECT", "local"):
                self.assertNotIn(forbidden, proc.stdout)
        self.write("INSERT INTO station_manifest VALUES ('2026-12-16','S001','PUBLISHED',3);")
        self.deploy("2.0.0")
        self.assertEqual(self.request(health + "S001")["observation"], "UNKNOWN")
