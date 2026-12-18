from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dpr.builder import Product, propose, sample
from dpr.loader import PackageError
from dpr.workspace import Workspace
from tests.test_authoring import DDL, SQL


class Scenarios(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Workspace(Path(tmp.name) / "console")

    def test_generated_cases_use_real_executor_without_changing_draft(self):
        custom = propose(SQL, DDL, "station")["spec"] | dict(
            day="2026-12-16", scope="S001", confirmed=True,
            csv="received_on,warehouse,receipt_id,phase\n2026-12-16,S001,1,OK",
            manifest="received_on,warehouse,state,expected_rows\n2026-12-16,S001,READY,1")
        for spec in [sample("station"), sample("project"), custom]:
            original = deepcopy(spec)
            preview = self.ws.preview(spec)
            self.assertIn("suite", preview)
            suite = preview["suite"]
            self.assertTrue(suite["passed"])
            self.assertEqual({case["id"]: case["observed"] for case in suite["cases"]}, {
                "zero": "OK", "missing": "NOT_READY", "pending": "NOT_READY",
                "conflict": "CHECK_FAILED", "duplicate": "CHECK_FAILED", "mismatch": "CHECK_FAILED",
                "forbidden": "FORBIDDEN", "anonymous": "UNAUTHENTICATED", "openDay": "INVALID_ARGUMENT"})
            self.assertNotIn("data", json.dumps(suite))
            self.assertEqual(spec, original)
            self.assertIsNotNone(preview["proof"])
        self.assertEqual(len(self.ws.catalog()["products"]), 2)

    def test_faults_in_actual_execution_invalidate_proof_even_when_original_succeeds(self):
        execute = Product.preview
        for fault in [dict(rule="wrong"), dict(data={"private": 90210})]:
            def broken(product):
                r = execute(product)
                return r | fault if r.get("rule") == "reconcile" else r
            with patch.object(Product, "preview", broken):
                preview = self.ws.preview(sample("station"))
            self.assertIsNone(preview["proof"])
            self.assertFalse(preview["suite"]["passed"])
            self.assertNotIn("90210", str(preview["suite"]))

    def test_expected_metric_is_optional_independent_and_bound(self):
        spec = sample("station")
        wrong = self.ws.preview(spec, expected=0)
        self.assertFalse(wrong["suite"]["passed"])
        self.assertIsNone(wrong["proof"])
        self.assertNotIn("data", wrong["result"])
        self.assertEqual(wrong["diagnosis"]["code"], "metric")
        right = self.ws.preview(spec, expected=3)
        self.assertTrue(right["proof"])
        with self.assertRaises(PackageError):
            self.ws.publish(spec, right["proof"], True)
        for bad in [True, -1, 1.5, "3"]:
            with self.assertRaises(PackageError):
                self.ws.preview(spec, expected=bad)

    def test_diagnosis_never_rewrites_evidence_or_permissions(self):
        spec = sample("project")
        for changes, code in [
            (dict(manifest=""), "missing"),
            (dict(manifest=spec["manifest"].replace("READY", "HOLD")), "pending"),
            (dict(manifest=spec["manifest"].replace(",4", ",7")), "reconcile"),
            (dict(manifest=spec["manifest"] + spec["manifest"].splitlines()[1]), "manifest"),
            (dict(csv=spec["csv"] + spec["csv"].splitlines()[1]), "uniqueRows"),
            (dict(scope="D99"), "forbidden")]:
            preview = self.ws.preview(spec | changes)
            self.assertIsNone(preview["proof"])
            self.assertEqual(preview["diagnosis"]["code"], code)
            self.assertFalse(preview["diagnosis"]["patch"])
            self.assertNotIn("data", preview["result"])
            self.assertNotIn("P01", str(preview["diagnosis"]))

    def test_only_valid_authorized_parameter_normalization_can_be_suggested(self):
        spec = sample("project") | dict(day=" 2026/12/16 ", scope="D01 ")
        failed = self.ws.preview(spec)
        self.assertIsNone(failed["proof"])
        fix = failed["diagnosis"]["patch"]
        self.assertEqual(fix, {"day": "2026-12-16", "scope": "D01"})
        self.assertEqual(self.ws.preview(spec | fix)["result"]["data"], {"overdue_count": 2})
        self.assertFalse(self.ws.preview(spec | {"scope": "D99 "})["diagnosis"]["patch"])

    def test_exported_report_distinguishes_failed_sample_from_successful_probes(self):
        spec = sample("project") | {"manifest": ""}
        suite = self.ws.preview(spec)["suite"]
        self.assertTrue(suite["passed"])
        self.assertEqual(suite.get("trial"), {"status": "NOT_READY", "stage": "manifest"})
        self.assertEqual(len(suite["draft_sha256"]), 64)
        self.assertNotIn("P01", json.dumps(suite))
        changed = self.ws.preview(spec | {"purpose": "revised"})["suite"]
        self.assertNotEqual(changed["draft_sha256"], suite["draft_sha256"])
