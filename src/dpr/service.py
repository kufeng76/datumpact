"""The consumer boundary shared by HTTP and MCP. No administrative operations."""
import hashlib
import sqlite3

from .events import Events
from .executor import execute
from .host import Host
from .loader import PackageError
from .policy import authenticated, authorize, business_today, visible


def identity(host, token):
    if token and token.isascii():
        key = hashlib.sha256(token.encode()).hexdigest()
        return host.config["identities"].get(key)


class Service:
    def __init__(self, home):
        self.home = home
        host = Host(home)
        self.events = Events(host.catalog.home)
        for row in host.catalog.list():
            if row["deployed"]:
                host.probe(host.resolve(row["name"]))

    def call(self, token, operation, name="", parameters=None, q="", *, evidence=False):
        try:
            host = Host(self.home)
            principal = identity(host, token)
            if not authenticated(principal):
                return {"status": "UNAUTHENTICATED"}
            def permitted(plan):
                return visible(plan, principal)

            if operation == "search":
                products = []
                for row in host.catalog.list():
                    if row["deployed"]:
                        plan = host.resolve(row["name"], permitted=permitted)
                        if plan:
                            purpose = plan.description.get("purpose", "")
                            if q.casefold() in (plan.name + " " + purpose).casefold():
                                products.append(dict(product=plan.name, version=plan.version, purpose=purpose))
                return dict(status="OK", products=products)
            plan = host.resolve(name, permitted=permitted)
            if plan is None:
                return {"status": "NOT_FOUND"}
            if operation == "describe":
                return dict(status="OK", product=name, version=plan.version,
                            description=plan.description, requestSchema=plan.validator.schema,
                            output={plan.column: dict(type="integer", minimum=plan.minimum)},
                            lineage=plan.lineage)
            if operation == "health":
                denied = authorize(plan, parameters, principal, host.today or business_today())
                if denied:
                    return dict(status=denied)
                return self.events.health(plan, parameters, host.binding(plan))
            if operation == "query":
                result = execute(plan, lambda t: host.acquire(plan, t), parameters, principal, host.today, evidence=evidence)
                self.events.record(plan, parameters, result, host.binding(plan))
                return result
            return {"status": "INVALID_ARGUMENT"}
        except (sqlite3.Error, OSError, PackageError, ValueError, TypeError, KeyError):
            return {"status": "SOURCE_UNAVAILABLE"}
