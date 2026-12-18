"""Host bindings for the two bundled synthetic demonstrations only."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path
import sqlite3

from dpr.contracts import PackageError, check, compile_draft
from dpr.contracts.loader import read
from dpr.runtime import Host, execute

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@dataclass(frozen=True)
class Example:
    directory: str
    digest: str
    principal: dict
    scenarios: tuple[str, ...]


EXAMPLES_BY_NAME = {
    "project.overdue_count": Example(
        "project-overdue", "2315329491f931d26d44019dcb366b1004db065dadb361c15d6f3a9163852270",
        dict(id="demo", roles=["project_reader"], effectiveDepartments=[f"D0{i}" for i in range(1, 9)]),
        ("D01", "D06", "D04", "D03"),
    ),
    "traffic.station_daily_volume": Example(
        "station-volume", "717b3c7062862e90156bfee0a9371606b5353158f1ab7889e2f048d2bac00157",
        dict(id="demo", roles=["station_reader"], effectiveStations=[f"S00{i}" for i in range(1, 8)]),
        ("S001", "S009"),
    ),
}


def bundled(name):
    example = EXAMPLES_BY_NAME[name]
    folder = EXAMPLES / example.directory
    plan = compile_draft(folder)
    if plan.name != name or folder.is_symlink():
        raise PackageError("Demo: invalid built-in product")
    script = read(folder, "tests/fixture.sql", "Demo fixture")
    if sha256(script.encode()).hexdigest() != example.digest:
        raise PackageError("Demo: unexpected fixture digest")

    return plan, script


def demo(name, params=None):
    example = EXAMPLES_BY_NAME[name]
    plan, script = bundled(name)

    @contextmanager
    def acquire(budget):
        with closing(sqlite3.connect(":memory:", timeout=budget)) as db:
            db.executescript(script)
            yield db

    for scenario in example.scenarios if params is None else (None,):
        request = {plan.day: "2026-12-16", plan.scope: scenario} if scenario else params
        result = execute(plan, acquire, request, example.principal, date(2026, 12, 17))
        if scenario:
            result["scenario"] = scenario
        yield {"mode": "Demo", **result}


def init_demo(home, token):
    """Build a new, isolated synthetic deployment. Activation is a separate operation."""
    import json

    if not token.isascii() or len(token) < 24 or not token.isprintable():
        raise PackageError("set DPR_TOKEN to a random ASCII token of at least 24 characters")
    home = home.absolute()
    home.mkdir(parents=True, mode=0o700, exist_ok=False)
    principal = {"id": "demo", "roles": []}
    sources = {}
    for name, example in EXAMPLES_BY_NAME.items():
        plan, script = bundled(name)
        database = home / (plan.connection + ".sqlite")
        with closing(sqlite3.connect(database)) as db:
            db.executescript(script)
        sources[plan.connection] = dict(product=name, path=str(database), tables=sorted(plan.tables),
                                        role=plan.role, grants=plan.grants)
        principal["roles"].extend(example.principal["roles"])
        principal[plan.grants] = example.principal[plan.grants]
        folder = home / "candidates" / example.directory
        for file in ("runtime.yaml", "product.odps.yaml", "contracts/source.odcs.yaml",
                     "contracts/result.odcs.yaml", "query.sql"):
            target = folder / file
            target.parent.mkdir(parents=True, exist_ok=True)
            text = read(EXAMPLES / example.directory, file, "Demo candidate")
            target.write_text(text.replace("status: draft", "status: active"), encoding="utf-8")
    config = dict(demo_today="2026-12-17", sources=sources, identities={sha256(token.encode()).hexdigest(): principal})
    (home / "host.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    return dict(status="INITIALIZED", mode="Demo", candidates=str(home / "candidates"))


def deploy_demo(home, token):
    """Simulate review only for the two bundled fixtures on a brand-new host."""
    init_demo(home, token)
    host = Host(home)
    for name, example in EXAMPLES_BY_NAME.items():
        sha = host.catalog.install(home / "candidates" / example.directory)["sha256"]
        plan, _ = bundled(name)
        result = host.trial(sha, {plan.day: "2026-12-16", plan.scope: example.scenarios[0]},
                            example.principal)
        check(result["status"] == "OK", "Demo", "fixture failed")
        host.approve(sha)
        host.activate(sha)
