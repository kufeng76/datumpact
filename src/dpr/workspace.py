"""Local console administrator. Never accept a path, principal or connector from HTTP."""
from contextlib import closing, contextmanager, ExitStack
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import secrets
import sqlite3
from threading import RLock

from .builder import build, inspect_sql
from .sandbox import remap, starter
from .demo import EXAMPLES_BY_NAME, bundled, init_demo
from .executor import execute
from .host import Host
from .loader import check
from .service import Service, identity


def write_private(path, text):
    temp = path.with_name(secrets.token_hex(16))
    with os.fdopen(os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        file.write(text)
    temp.replace(path)


@contextmanager
def simulated(name, scenario, params):
    """Faults only affect a new in-memory copy of the reviewed built-in fixture."""
    plan, script = bundled(name)
    if name == "project.overdue_count":
        table, state, total, predicate = "batch", "state", "expected_rows", "snapshot_date=:day AND dept_id=:dept"
    else:
        table, state, total = "station_manifest", "publication", "total"
        predicate = "pass_date=:pass_date AND station_id=:station_id"
    action = {"late": f"UPDATE {table} SET {state}='LOADING'",
              "missing": f"DELETE FROM {table}",
              "mismatch": f"UPDATE {table} SET {total}={total}+1"}[scenario]
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(script)
        db.execute(action + " WHERE " + predicate, params)
        db.commit()
        yield db


class Workspace:
    def __init__(self, folder):
        self.home = Path(folder).absolute()
        self.lock = RLock()
        self.secret = secrets.token_bytes(32)
        marker = self.home / "consumer.key"
        if not self.home.exists():
            self.token = secrets.token_urlsafe(32)
            init_demo(self.home, self.token)
            host = Host(self.home)
            for name, example in EXAMPLES_BY_NAME.items():
                sha = host.catalog.install(self.home / "candidates" / example.directory)["sha256"]
                plan, _ = bundled(name)
                result = host.trial(sha, {plan.day: "2026-12-16", plan.scope: example.scenarios[0]},
                                    example.principal)
                check(result["status"] == "OK", "Demo", "fixture failed")
                host.approve(sha)
                host.activate(sha)
            write_private(marker, self.token)
        check(marker.is_file() and not marker.is_symlink() and not self.home.is_symlink(),
              "console", "请选择新的控制台目录或已有沙箱")
        self.token = marker.read_text()
        self.service = Service(self.home)

    def catalog(self):
        host = Host(self.home)
        principal = identity(host, self.token)
        check(principal, "console", "本机身份已失效")
        products = {}
        with host.catalog.connect() as db:
            history = db.execute("SELECT name,action,happened,version FROM changes LEFT JOIN packages "
                                 "USING(name,sha256) ORDER BY seq DESC LIMIT 100").fetchall()
            for row in host.catalog.list():
                name = row["name"]
                if name in products and not row["deployed"]:
                    continue
                plan = host.package(db, row["sha256"])
                source = host.config["sources"][plan.connection]
                defaults = source.get("defaults", {plan.day: "2026-12-16", plan.scope: principal[plan.grants][0]})
                files = json.loads(db.execute("SELECT artifact FROM packages WHERE sha256=?",
                                              (row["sha256"],)).fetchone()[0])
                products[name] = dict(**row, description=plan.description, builtin=name in EXAMPLES_BY_NAME,
                                      lineage=plan.lineage, day=plan.day, scope=plan.scope,
                                      grants=principal[plan.grants], role=plan.role, defaults=defaults,
                                      tables=sorted(plan.tables), column=plan.column, sql=files["query.sql"],
                                      ready=plan.ready, rules=[r.name for r in plan.checks],
                                      schema=plan.validator.schema, minimum=plan.minimum)
        workspace = str(self.home.relative_to(Path.cwd())) if self.home.is_relative_to(Path.cwd()) else str(self.home)
        return dict(products=list(products.values()), versions=host.catalog.list(), workspace=workspace,
                    history=[dict(r) for r in history])

    def query(self, name, parameters, scenario="normal"):
        if scenario == "normal":
            return self.service.call(self.token, "query", name, parameters, evidence=True)
        check(name in EXAMPLES_BY_NAME and scenario in ("late", "missing", "mismatch"), "场景", "仅限内置沙箱")
        host = Host(self.home)
        plan = host.resolve(name)
        check(plan, "产品", "未激活")
        return execute(plan, lambda _: simulated(name, scenario, parameters), parameters,
                       identity(host, self.token), host.today, evidence=True)

    def proof(self, spec):
        with Host(self.home).catalog.connect() as db:
            revision = db.execute("SELECT MAX(seq) FROM changes WHERE name=?", (spec["name"],)).fetchone()[0]
        payload = json.dumps([revision, spec], sort_keys=True).encode()
        return hmac.new(self.secret, payload, sha256).hexdigest()

    def preview(self, spec):
        draft = build(spec)
        result = draft.preview()
        return dict(result=result, params=draft.params, files=draft.files,
                    proof=self.proof(spec) if result["status"] == "OK" else None)

    def publish(self, spec, proof, reviewed):
        check(reviewed is True and type(proof) is str and hmac.compare_digest(self.proof(spec), proof),
              "审核", "请先成功试跑并审核相同内容")
        product = build(spec, active=True)
        plan = product.plan
        host = Host(self.home)
        sources = host.config["sources"]
        check(plan.connection not in sources, "版本", "已存在，请增加版本号后重新试跑")
        current = host.resolve(plan.name)
        if current:
            check(current.role == plan.role and current.grants == plan.grants, "权限", "不能切换授权类型")
        source = self.home / (plan.connection + ".sqlite")
        archive = self.home / (plan.connection + ".zip")
        check(not source.exists() and not source.is_symlink() and not archive.exists()
              and not archive.is_symlink(), "版本", "工作区已有此版本")
        config = self.home / "host.json"
        previous = config.read_text()
        # Publish through a private Host. Keep intermediate registry entries invisible to consumers.
        with ExitStack() as cleanup:
            with archive.open("xb") as file:
                cleanup.callback(archive.unlink, missing_ok=True)
                file.write(product.archive())
            source.touch(mode=0o600, exist_ok=False)
            cleanup.callback(source.unlink, missing_ok=True)
            with product.provision(source):
                pass
            sources[plan.connection] = dict(path=str(source), tables=sorted(plan.tables), role=plan.role,
                                            grants=plan.grants, product=plan.name, defaults=product.params)
            with host.catalog.atomic():
                sha = host.catalog.install(archive)["sha256"]
                result = host.trial(sha, product.params, identity(host, self.token))
                check(result["status"] == "OK", "试运行", "最终制品检查未通过")
                host.approve(sha)
                host.activate(sha)
                write_private(config, json.dumps(host.config, indent=2))
                cleanup.callback(write_private, config, previous)
            cleanup.pop_all()
        return dict(status="OK", name=plan.name, version=plan.version, sha256=sha)

    def change(self, action, name, version):
        host = Host(self.home)
        current = host.resolve(name)
        check((current.version if current else None) == version, "版本", "版本已变化，请刷新")
        if action == "rollback":
            host.rollback(name)
        else:
            host.disable(name)
        return {"status": "OK"}

    def dispatch(self, action, body):
        with self.lock:
            if action == "export":
                return build(body["spec"]).archive()
            if action == "inspect":
                table, cols, column, day, scope = inspect_sql(**body)
                return dict(table=table, columns=list(cols), column=column, day=day, scope=scope)
            if action in ("rollback", "disable"):
                return self.change(action, **body)
            if action == "sample":
                return starter(**body)
            if action == "remap":
                return remap(**body)
            handlers = {"catalog": self.catalog, "query": self.query,
                        "preview": self.preview, "publish": self.publish}
            check(action in handlers, "console", "未知操作")
            return handlers[action](**body)
