"""Regression coverage for M2 identity, health and request decoding boundaries."""
from hashlib import sha256
import secrets
import shutil

from dpr.__main__ import params
from dpr.host import Host
from dpr.loader import PackageError
from dpr.service import Service
from tests.test_deploy import LocalTest, NAME, PARAMS, WHO


class Review(LocalTest):
    def setUp(self):
        super().setUp()
        self.token = secrets.token_urlsafe()
        self.key = sha256(self.token.encode()).hexdigest()
        self.config["identities"][self.key] = WHO
        self.configure()
        self.sha = self.deploy()
        self.service = Service(self.home)

    def test_rebinding_never_reuses_health_from_different_database(self):
        self.service.call(self.token, "query", NAME, PARAMS)
        other = self.root / "other.sqlite"
        shutil.copyfile(self.source, other)
        self.config["sources"]["traffic_readonly"]["path"] = str(other)
        self.configure()
        host = Host(self.home)
        host.trial(self.sha, PARAMS, WHO)
        host.approve(self.sha)
        host.activate(self.sha)
        self.assertEqual(self.service.call(self.token, "health", NAME, PARAMS)["observation"], "UNKNOWN")

    def test_invisible_product_does_not_disclose_binding_drift(self):
        self.config["identities"][self.key] = dict(WHO, roles=[])
        self.config["sources"].clear()
        self.configure()
        self.assertEqual(self.service.call(self.token, "describe", NAME),
                         self.service.call(self.token, "describe", "missing"))
        self.assertEqual(self.service.call(self.token, "search"), {"status": "OK", "products": []})

    def test_cli_rejects_duplicate_parameter_instead_of_silently_picking_one(self):
        with self.assertRaises(PackageError):
            params('{"station_id":"S001","station_id":"S002"}')
