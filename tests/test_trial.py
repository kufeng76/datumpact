"""Keep the independent trial separate from the department walkthrough."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Trial(unittest.TestCase):
    def test_no_answers_and_same_commands(self):
        commands = []
        for name in ("10-First-Trial.md", "10-First-Trial.en.md"):
            card = (ROOT / "docs" / name).read_text()
            for token in ("10", "S002", "S005", "2026", "unset DPR_TOKEN", "10-First-Trial"):
                self.assertIn(token, card)
            for answer in ("NOT_READY", "vehicle_count", "HTTP 409", "10-Trial-Review"):
                self.assertNotIn(answer, card)
            commands.append(re.findall(r"```sh\n(.*?)```", card, re.S))
        self.assertEqual(len(commands[0]), 4)
        self.assertEqual(commands[0], commands[1])

    def test_opt_in_feedback(self):
        form = (ROOT / ".github/ISSUE_TEMPLATE/first_run.md").read_text()
        for item in ("Version", "OS", "setup time", "route", "assistance", "complete",
                     "own SQL", "independent", "voluntary", "credentials", "客户配置"):
            self.assertIn(item, form)

    def test_observer_evidence_on_both_protocols(self):
        import asyncio
        from tools.demo_m2 import TRAFFIC, parameters, post
        from tools.tour.lifecycle import console, Demo

        async def inspect(host):
            async with host.client() as mcp:
                for station, status in (("S002", "OK"), ("S005", "NOT_READY"), ("S009", "FORBIDDEN")):
                    params = parameters(TRAFFIC, station)
                    rest = post(host.url, host.token, TRAFFIC, params)
                    rpc = await mcp.call_tool("query_product", dict(product_id=TRAFFIC, parameters=params))
                    self.assertFalse(rpc.isError)
                    for result in (rest, rpc.structuredContent):
                        self.assertEqual(result["status"], status)
                        self.assertEqual(result["version"], "1.0.0")
                        if status == "OK":
                            self.assertEqual(result["data"], {"vehicle_count": 0})
                        else:
                            self.assertNotIn("data", result)

        with console() as (home, url):
            asyncio.run(asyncio.wait_for(inspect(Demo(home, url)), 30))
