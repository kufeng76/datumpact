from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from dpr.host import Host
from dpr.service import Service
from tests.test_deploy import LocalTest, NAME, PARAMS, WHO, candidate

ROOT = Path(__file__).resolve().parents[1]


class Admin(unittest.TestCase):
    def test_real_management_commands(self):
        with TemporaryDirectory() as work:
            home = Path(work) / "home"
            env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), DPR_TOKEN=secrets.token_urlsafe())

            def run(*args, code=0):
                proc = subprocess.run([sys.executable, "-m", "dpr", "--home", home, *args],
                                      env=env, text=True, capture_output=True, timeout=15)
                self.assertEqual(proc.returncode, code, proc.stderr)
                self.assertNotIn(env["DPR_TOKEN"], proc.stdout + proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                return json.loads(proc.stdout) if proc.stdout else None

            run("init-demo")
            run("init-demo", code=2)
            folder = home / "candidates" / "station-volume"
            self.assertEqual(run("validate", folder)["status"], "VALID")
            sha = run("import", folder)["sha256"]
            run("approve", sha, code=2)
            self.assertEqual(run("trial", sha, "--params", json.dumps(PARAMS))["status"], "OK")
            run("approve", sha)
            run("activate", sha)
            self.assertTrue(run("list")[0]["deployed"])
            run("disable", NAME)
            self.assertFalse(run("list")[0]["deployed"])
            run("rollback", NAME)
            self.assertTrue(run("list")[0]["deployed"])


class Switch(LocalTest):
    def test_request_pins_plan_across_concurrent_promotion(self):
        token = secrets.token_urlsafe()
        self.config["identities"][hashlib.sha256(token.encode()).hexdigest()] = WHO
        self.configure()
        self.deploy()
        folder = candidate(self.root, "2.0.0")
        query = folder / "query.sql"
        query.write_text(query.read_text().replace("COUNT(*)", "COUNT(*) + 1"))
        sha = self.catalog.install(folder)["sha256"]
        self.host.trial(sha, PARAMS, WHO)
        self.host.approve(sha)
        service = Service(self.home)
        pinned, resume = Event(), Event()
        original = Host.acquire

        @contextmanager
        def pause(host, plan, seconds):
            if plan.version == "1.0.0":
                pinned.set()
                self.assertTrue(resume.wait(5))
            with original(host, plan, seconds) as db:
                yield db

        with patch.object(Host, "acquire", pause), ThreadPoolExecutor(1) as pool:
            future = pool.submit(service.call, token, "query", NAME, PARAMS)
            try:
                self.assertTrue(pinned.wait(5))
                self.host.activate(sha)
                new = service.call(token, "query", NAME, PARAMS)
            finally:
                resume.set()
            old = future.result(timeout=5)
        self.assertEqual((old["version"], old["data"]), ("1.0.0", {"vehicle_count": 3}))
        self.assertEqual((new["version"], new["data"]), ("2.0.0", {"vehicle_count": 4}))
        self.config["identities"].clear()
        self.configure()
        self.host.rollback(NAME)
        self.assertEqual(service.call(token, "query", NAME, PARAMS)["status"], "UNAUTHENTICATED")
