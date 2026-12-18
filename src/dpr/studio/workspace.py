"""Local console administrator. Never accept a path, principal or connector from HTTP."""
from contextlib import closing, contextmanager, ExitStack
import json
import os
from pathlib import Path
import secrets
import sqlite3
from threading import RLock

from dpr.assistant import Ollama, assist
from dpr.authoring.builder import archive_files, build, propose
from dpr.authoring.sandbox import remap, starter, states
from dpr.authoring.inputs import adapt_query, inspect_sql, check_text
from dpr.contracts import check
from dpr.demo import EXAMPLES_BY_NAME, bundled, deploy_demo
from dpr.runtime import Host, Service, execute
from dpr.runtime.service import identity
from . import reviews
from .drafts import Drafts
from .monitor import Monitor
from .scenarios import evaluate
from .team import Team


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
            deploy_demo(self.home, self.token)
            write_private(marker, self.token)
        check(marker.is_file() and not marker.is_symlink() and not self.home.is_symlink(),
              "console", "请选择新的控制台目录或已有沙箱")
        self.token = marker.read_text()
        self.service = Service(self.home)
        self.monitor = Monitor(self.service.events)
        self.drafts = Drafts(self.home)
        reviews.initialize(Host(self.home).catalog)
        self.team = Team(self)
        model = os.environ.get("DPR_OLLAMA_MODEL")
        self.provider = Ollama(model) if model else None

    def catalog(self):
        host = Host(self.home)
        principal = identity(host, self.token)
        check(principal, "console", "本机身份已失效")
        products = {}
        with host.catalog.connect() as db:
            decisions = db.execute("SELECT * FROM studio_reviews ORDER BY seq DESC LIMIT 100").fetchall()
            history = db.execute("SELECT name,action,happened,version,actor FROM changes LEFT JOIN packages "
                                 "USING(name,sha256) LEFT JOIN studio_deployments ON change_seq=seq "
                                 "ORDER BY seq DESC LIMIT 100").fetchall()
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
        return dict(workspace=workspace, products=list(products.values()), versions=host.catalog.list(), model=self.provider is not None,
                    history=[dict(r) for r in history], decisions=[dict(r) for r in decisions])

    def query(self, name, parameters, scenario="normal"):
        if scenario == "normal":
            return self.service.call(self.token, "query", name, parameters, evidence=True)
        check(name in EXAMPLES_BY_NAME and scenario in ("late", "missing", "mismatch"), "场景", "仅限内置沙箱")
        host = Host(self.home)
        plan = host.resolve(name)
        check(plan, "产品", "未激活")
        return execute(plan, lambda _: simulated(name, scenario, parameters), parameters,
                       identity(host, self.token), host.today, evidence=True)

    def monitor_health(self, name, parameters):
        result = self.service.call(self.token, "health", name, parameters)
        return {k: result[k] for k in ("status", "product", "version", "observation", "observed_at") if k in result}

    def compare(self, name, before, after):
        with Host(self.home).catalog.connect() as db:
            return reviews.compare(db, name, before, after)

    def preview(self, spec, expected=None):
        report = evaluate(build(spec), expected)
        report.update(proof=None, review=None)
        if report["result"]["status"] == "OK":
            product = build(spec, active=True)
            with Host(self.home).catalog.connect() as db:
                db.execute("BEGIN")
                review = reviews.candidate(db, product)
                report["review"] = review
                if not review["blocked"]:
                    report["proof"] = reviews.signature(db, self.secret, spec, expected, review)
        return report

    def reject(self, spec, proof, reason, expected=None, note="", *, author="admin", reviewer="admin", draft=None):
        check_text(note, "修改意见", 240)
        check(isinstance(reason, str) and reason in reviews.REASONS, "审核", "请选择退回原因")
        product = build(spec, active=True)
        with Host(self.home).catalog.connect(True) as db:
            review = reviews.authorize_review(db, self.secret, spec, expected, product, proof)
            reviews.record(db, product.plan.name, review, expected, reason, author, reviewer, note.strip(), draft)
        return dict(status="OK")

    def publish(self, spec, proof, reviewed, expected=None, accept_breaking=False, *,
                author="admin", reviewer="admin"):
        check(reviewed is True, "审核", "请确认已审核当前版本")
        product = build(spec, active=True)
        plan = product.plan
        host = Host(self.home)
        with host.catalog.connect() as db:
            review = reviews.authorize_review(db, self.secret, spec, expected, product, proof)
            check(not review["breaking"] or accept_breaking is True, "审核", "请明确确认不兼容变更")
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
                with host.catalog.connect() as db:
                    review = reviews.authorize_review(db, self.secret, spec, expected, product, proof)
                    reviews.record(db, plan.name, review, expected, author=author, reviewer=reviewer)
                sha = host.catalog.install(archive)["sha256"]
                check(sha == review["target"]["sha256"], "审核", "制品摘要与审核记录不符")
                result = host.trial(sha, product.params, identity(host, self.token))
                check(result["status"] == "OK", "试运行", "最终制品检查未通过")
                if expected is not None:
                    check(result["data"][plan.column] == expected, "试运行", "最终指标与业务预期不符")
                host.approve(sha)
                host.activate(sha)
                self._record_actor(host, reviewer)
                write_private(config, json.dumps(host.config, indent=2))
                cleanup.callback(write_private, config, previous)
            cleanup.pop_all()
        return dict(status="OK", name=plan.name, version=plan.version, sha256=sha)

    @staticmethod
    def _record_actor(host, actor):
        # Called immediately after the deployment in the same write transaction.
        with host.catalog.connect() as db:
            db.execute("INSERT INTO studio_deployments SELECT MAX(seq), ? FROM changes", (actor,))

    def change(self, action, name, version, *, actor="admin"):
        host = Host(self.home)
        with host.catalog.atomic():
            current = host.resolve(name)
            check((current.version if current else None) == version, "版本", "版本已变化，请刷新")
            if action == "rollback":
                host.rollback(name)
            else:
                host.disable(name)
            self._record_actor(host, actor)
        return {"status": "OK"}

    def dispatch(self, action, body):
        # A slow inference must not block catalog operations or queries.
        if action == "assist":
            return assist(self.provider, **body)
        with self.lock:
            if action == "draft-zip":
                return archive_files(propose(**body)["files"])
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
            handlers = {"states": states, "adapt": adapt_query,
                        "monitor": self.monitor.report, "monitor-ack": self.monitor.acknowledge,
                        "monitor-health": self.monitor_health, "compare": self.compare, "reject": self.reject,
                        "propose": propose, "drafts": self.drafts.list, "open": self.drafts.open,
                        "save": self.drafts.save, "discard": self.drafts.discard,
                        "catalog": self.catalog, "query": self.query,
                        "preview": self.preview, "publish": self.publish}
            check(action in handlers, "console", "未知操作")
            return handlers[action](**body)
