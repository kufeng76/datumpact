"""Local console identities, scoped access and cross-session review handoff."""
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import re
import secrets
import sys

from dpr.contracts.resources import SOURCE_CHECKOUT
from dpr.contracts import check
from dpr.demo import EXAMPLES_BY_NAME
from dpr.runtime import Host
from dpr.runtime.policy import visible
from dpr.runtime.service import identity


class AccessDenied(Exception):
    pass


PERMISSIONS = {
    "developer": {"drafts", "save", "discard", "open", "sample", "remap", "states", "adapt", "inspect", "assist", "propose",
                  "draft-zip", "preview", "export", "submit", "withdraw", "queue"},
    "reviewer": {"queue", "candidate", "decide"},
    "operator": {"monitor", "monitor-ack", "monitor-health", "disable", "rollback"},
    "consumer": {"query", "monitor-health"},
}
ADMIN = dict(name="admin", role="admin")


class Team:
    def __init__(self, workspace):
        self.ws = workspace
        self.catalog = Host(workspace.home).catalog
        self.pending = {}
        with self.catalog.connect(True) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS studio_deployments(
                change_seq INTEGER PRIMARY KEY REFERENCES changes(seq), actor TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS studio_members(
                name TEXT PRIMARY KEY, role TEXT NOT NULL, revision INTEGER NOT NULL,
                product TEXT, scope TEXT, digest TEXT UNIQUE)""")
            db.execute("""CREATE TABLE IF NOT EXISTS studio_access(
                seq INTEGER PRIMARY KEY, name TEXT, role TEXT, action TEXT,
                revision INTEGER, happened TEXT DEFAULT CURRENT_TIMESTAMP)""")

    def authenticate(self, supplied, admin):
        if not supplied or not supplied.isascii():
            raise AccessDenied
        if hmac.compare_digest(supplied, admin):
            return ADMIN
        with self.catalog.connect() as db:
            row = db.execute("SELECT name,role,revision,product,scope FROM studio_members WHERE digest=?",
                             (sha256(supplied.encode()).hexdigest(),)).fetchone()
        if not row or row["role"] not in PERMISSIONS:
            raise AccessDenied
        return dict(row)

    def members(self):
        with self.catalog.connect() as db:
            return dict(items=[dict(r) for r in db.execute(
                "SELECT name,role,revision,product,scope FROM studio_members WHERE digest IS NOT NULL ORDER BY name")],
                history=[dict(r) for r in db.execute("SELECT * FROM studio_access ORDER BY seq DESC LIMIT 100")])

    def save(self, name, role, product=None, scope=None, revision=None):
        check(type(name) is str and re.fullmatch("[a-z][a-z0-9_.-]{0,31}", name) and name != "admin",
              "成员", "使用小写字母开头的标识，最长 32 位，保留 admin")
        check(type(role) is str and role in PERMISSIONS, "成员", "请选择有效角色")
        if role == "consumer":
            host = Host(self.ws.home)
            principal = identity(host, self.ws.token)
            plan = host.resolve(product)
            check(plan and visible(plan, principal) and scope in principal[plan.grants], "成员", "产品或授权范围无效")
        else:
            check(product is None and scope is None, "成员", "仅数据消费可指定范围")
        key = secrets.token_urlsafe(32)
        digest = sha256(key.encode()).hexdigest()
        with self.catalog.connect(True) as db:
            if revision is None:
                check(not db.execute("SELECT 1 FROM studio_members WHERE name=?", (name,)).fetchone(),
                      "成员", "标识已使用，请使用新标识")
                db.execute("INSERT INTO studio_members VALUES (?,?,1,?,?,?)", (name, role, product, scope, digest))
                action = "create"
            else:
                check(type(revision) is int and db.execute(
                    "UPDATE studio_members SET role=?,product=?,scope=?,digest=?,revision=revision+1 "
                    "WHERE name=? AND revision=? AND digest IS NOT NULL",
                    (role, product, scope, digest, name, revision)).rowcount, "成员", "授权已变化，请刷新")
                action = "update"
            self._log(db, name, action)
        self._invalidate(name)
        return dict(key=key)

    @staticmethod
    def _log(db, name, action):
        db.execute("INSERT INTO studio_access(name,role,action,revision) "
                   "SELECT name,role,?,revision FROM studio_members WHERE name=?", (action, name))

    def revoke(self, name, revision):
        with self.catalog.connect(True) as db:
            check(type(revision) is int and db.execute(
                "UPDATE studio_members SET digest=NULL,scope=NULL,product=NULL,revision=revision+1 "
                "WHERE name=? AND revision=? AND digest IS NOT NULL", (name, revision)).rowcount,
                "成员", "授权已变化，请刷新")
            self._log(db, name, "revoke")
        self._invalidate(name)
        return dict(status="OK")

    def _invalidate(self, name):
        self.pending = {k: v for k, v in self.pending.items() if v["author"] != name}

    def directory(self, actor):
        role = actor["role"]
        if role == "admin":
            result = self.ws.catalog() | dict(session=actor)
            if not SOURCE_CHECKOUT:
                result["installed_python"] = sys.executable
            return result
        result = dict(session=actor, products=[], versions=[], decisions=[], history=[],
                      model=role == "developer" and self.ws.provider is not None)
        if role == "operator":
            full = self.ws.catalog()
            result["versions"] = full["versions"]
            result["history"] = full["history"]
            fields = ("name", "version", "description", "builtin", "scope", "day", "grants", "deployed", "defaults")
            result["products"] = [{k: p[k] for k in fields} for p in full["products"]]
        if role == "consumer":
            host = Host(self.ws.home)
            principal = identity(host, self.ws.token)
            plan = host.resolve(actor["product"], permitted=lambda p: visible(p, principal))
            scope = actor["scope"]
            if plan and scope in principal[plan.grants]:
                defaults = host.config["sources"][plan.connection].get("defaults", {})
                result["products"].append(dict(name=plan.name, version=plan.version, deployed=True,
                    description=dict(purpose=plan.description.get("purpose", plan.name)), builtin=plan.name in EXAMPLES_BY_NAME,
                    day=plan.day, scope=plan.scope, column=plan.column, grants=[scope],
                    defaults={plan.day: defaults.get(plan.day, "2026-12-16"), plan.scope: scope}))
        return result

    def _sign(self, actor, proof):
        message = f'{actor["name"]}:{actor["revision"]}:{proof}'.encode()
        return hmac.new(self.ws.secret, message, sha256).hexdigest()

    def preview(self, actor, spec, expected=None):
        report = self.ws.preview(spec, expected)
        if report["proof"]:
            report["proof"] = self._sign(actor, report["proof"])
        return report

    def submit(self, actor, spec, proof, expected=None, draft=None):
        if draft is not None:
            check(type(draft) is dict and set(draft) == {"id", "revision"} and
                  type(draft["id"]) is str and type(draft["revision"]) is int, "提审", "请重新保存草稿")
            saved = self.ws.drafts.open(draft["id"], owner=actor["name"])
            check(saved["revision"] == draft["revision"] and
                  saved["spec"] == spec | dict(csv="", manifest="", confirmed=False),
                  "提审", "草稿已变化，请重新核对")
        # Rebuild the private handoff from verified input. Never give the reviewer
        # the author's fixture, a reusable proof or an editable release request.
        report = self.ws.preview(spec, expected)
        check(report["proof"] and type(proof) is str and proof.isascii() and
              hmac.compare_digest(proof, self._sign(actor, report["proof"])), "提审", "请本人重新试跑后提交")
        check(len(self.pending) < 64 and not any(p["author"] == actor["name"] and p["spec"]["name"] == spec["name"]
              for p in self.pending.values()), "提审", "请先处理或撤回待审版本")
        id = secrets.token_hex(16)
        self.pending[id] = dict(author=actor["name"], draft=draft, spec=spec, expected=expected, proof=report["proof"],
                                review=report["review"], tests=len(report["suite"]["cases"]),
                                submitted=datetime.now(timezone.utc).isoformat())
        return dict(id=id)

    def queue(self, actor):
        own = actor["role"] == "developer"
        pending = [dict(id=k, author=p["author"], name=p["spec"]["name"], version=p["spec"]["version"],
                        submitted=p["submitted"]) for k, p in self.pending.items()
                   if not own or p["author"] == actor["name"]]
        with self.catalog.connect() as db:
            rows = db.execute("SELECT * FROM studio_reviews WHERE ? OR author=? ORDER BY seq DESC LIMIT 100",
                              (not own, actor["name"]))
            decisions = [dict(r) for r in rows]
            if not own:
                for decision in decisions:
                    decision.pop("draft_id", None)
                    decision.pop("draft_revision", None)
            return dict(pending=pending, decisions=decisions)

    def _get(self, id):
        check(type(id) is str and id in self.pending, "审核", "提审已失效，请刷新列表")
        return self.pending[id]

    def candidate(self, id):
        p = self._get(id)
        spec = p["spec"]
        return dict(author=p["author"], tests=p["tests"], metric_checked=p["expected"] is not None,
                    review=p["review"], **{k: spec[k] for k in ("name", "purpose", "sql", "unique", "ready", "profile")})

    def withdraw(self, actor, id):
        check(self._get(id)["author"] == actor["name"], "审核", "只能撤回自己的提交")
        del self.pending[id]
        return dict(status="OK")

    def decide(self, actor, id, reviewed=False, reason=None, accept_breaking=False, note=""):
        p = self._get(id)
        check(actor["name"] != p["author"], "审核", "不能审核自己的提交")
        args = dict(spec=p["spec"], proof=p["proof"], expected=p["expected"],
                    author=p["author"], reviewer=actor["name"])
        if reason is None:
            check(note == "", "审核", "修改意见仅用于退回")
            result = self.ws.publish(**args, reviewed=reviewed, accept_breaking=accept_breaking)
        else:
            check(reviewed is False and accept_breaking is False, "审核", "不能同时批准和退回")
            result = self.ws.reject(**args, reason=reason, note=note, draft=p["draft"])
        del self.pending[id]
        return result

    def request(self, supplied, admin, action, body):
        with self.ws.lock:
            actor = self.authenticate(supplied, admin)
            role = actor["role"]
            if action != "catalog" and role != "admin" and action not in PERMISSIONS[role]:
                raise AccessDenied
            check(not body.keys() & {"actor", "author", "reviewer", "owner", "restriction"}, "请求", "身份由宿主确定")
            if action == "catalog":
                return self.directory(actor, **body)
            handlers = {"members": self.members, "member-save": self.save, "member-revoke": self.revoke,
                        "candidate": self.candidate}
            if action in handlers:
                return handlers[action](**body)
            shared = {"queue": self.queue, "decide": self.decide, "submit": self.submit, "withdraw": self.withdraw}
            if action in shared:
                check(action not in ("submit", "withdraw") or role == "developer", "提审", "请使用开发身份")
                return shared[action](actor, **body)
            if role == "consumer":
                return self.consume(actor, action, **body)
            if role == "developer" and action == "preview":
                return self.preview(actor, **body)
            if action in ("monitor-ack", "disable", "rollback"):
                body = dict(body, actor=actor["name"])
            if action in ("drafts", "open", "save", "discard"):
                body = dict(body, owner=actor["name"])
            if action != "assist":
                return self.ws.dispatch(action, body)
        return self.ws.dispatch(action, body)

    def consume(self, actor, action, name, parameters, scenario="normal"):
        check(scenario == "normal", "查询", "该身份不允许模拟查询")
        operation = "query" if action == "query" else "health"
        result = self.ws.service.call(self.ws.token, operation, name, parameters, evidence=True,
                                      restriction=(actor["product"], actor["scope"]))
        result.pop("scope", None)
        if result["status"] == "FORBIDDEN":
            return {"status": "FORBIDDEN"}
        return result
