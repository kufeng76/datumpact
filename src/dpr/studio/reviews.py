"""Studio-only comparison and decision history on the deployment transaction."""
from dataclasses import dataclass
from hashlib import sha256
import hmac
import json

from dpr.contracts import Plan, check
from dpr.contracts.artifacts import digest, serialize, verify
from dpr.contracts.loader import document

REASONS = {"semantics", "contract", "evidence", "tests"}
LABELS = {"purpose": "业务口径", "sql": "查询 SQL", "request": "请求参数", "output": "输出契约",
          "authorization": "角色与授权范围", "source": "来源表与字段", "manifest": "批次清单", "quality": "质量规则"}


def initialize(catalog):
    with catalog.connect(True) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS studio_reviews (
            seq INTEGER PRIMARY KEY, name TEXT NOT NULL, version TEXT NOT NULL, sha256 TEXT NOT NULL,
            base_version TEXT, base_sha TEXT, decision TEXT NOT NULL, reason TEXT,
            breaking INTEGER NOT NULL, metric_checked INTEGER NOT NULL, happened TEXT DEFAULT CURRENT_TIMESTAMP)""")
        columns = {r["name"] for r in db.execute("PRAGMA table_info(studio_reviews)")}
        for field in ("author", "reviewer", "note", "draft_id"):
            if field not in columns:
                db.execute(f"ALTER TABLE studio_reviews ADD COLUMN {field} TEXT")
        if "draft_revision" not in columns:
            db.execute("ALTER TABLE studio_reviews ADD COLUMN draft_revision INTEGER")


@dataclass
class Version:
    plan: Plan
    files: dict
    sha: str

    def ref(self):
        return dict(version=self.plan.version, sha256=self.sha)

    def fields(self):
        p = self.plan
        binding = document(self.files, "runtime.yaml", "review")
        source = document(self.files, binding["input"]["contract"], "review")
        columns = {obj["name"]: [(c["name"], c["logicalType"], c.get("required", False))
                                 for c in obj["properties"]] for obj in source["schema"]}
        return dict(purpose=p.description.get("purpose", ""), sql=self.files[binding["execution"]["statement"]],
                    request=p.validator.schema, output=dict(column=p.column, minimum=p.minimum),
                    authorization=dict(role=p.role, grants=p.grants, scope=p.scope), source=columns,
                    manifest=dict(ready=p.ready, query=binding["preflight"]["manifest"]),
                    quality=[dict(id=c.name, sql=c.query, expected=c.expected) for c in p.checks])


def registered(db, name, version):
    row = db.execute("SELECT artifact,sha256 FROM packages WHERE name=? AND version=?", (name, version)).fetchone()
    check(row, "对比", "找不到该产品版本")
    plan = verify(row["artifact"], row["sha256"])
    check(plan.name == name and plan.version == version and plan.status == "active", "对比", "版本或状态不符")
    return Version(plan, json.loads(row["artifact"]), row["sha256"])


def difference(base, target):
    changes = []
    if base:
        left, right = base.fields(), target.fields()
        changes = [dict(key=k, label=label, before=left[k], after=right[k])
                   for k, label in LABELS.items() if left[k] != right[k]]
    return dict(base=base.ref() if base else None, target=target.ref(), changes=changes,
                breaking=any(c["key"] in ("request", "output", "authorization") for c in changes))


def compare(db, name, before, after):
    check(before != after, "对比", "请选择两个不同版本")
    return difference(registered(db, name, before), registered(db, name, after))


def candidate(db, product):
    p = product.plan
    # Prefer the serving version. After disable, preserve the last reviewed baseline.
    previous = db.execute("""SELECT COALESCE(
        (SELECT sha256 FROM live WHERE name=?),
        (SELECT sha256 FROM changes WHERE name=? AND sha256 IS NOT NULL ORDER BY seq DESC LIMIT 1))""",
                          (p.name, p.name)).fetchone()[0]
    base = None
    if previous is not None:
        row = db.execute("SELECT version FROM packages WHERE name=? AND sha256=?", (p.name, previous)).fetchone()
        check(row, "审核", "基准版本缺失，请核对部署记录")
        base = registered(db, p.name, row[0])
    target = Version(p, product.files, digest(serialize(product.files)))
    review = difference(base, target)
    blocked = None
    if db.execute("SELECT 1 FROM packages WHERE name=? AND version=?", (p.name, p.version)).fetchone():
        blocked = "version"
    elif base and (base.plan.role, base.plan.grants) != (p.role, p.grants):
        blocked = "authorization"
    return review | dict(blocked=blocked)


def signature(db, secret, spec, expected, review):
    revisions = db.execute("""SELECT (SELECT MAX(seq) FROM changes WHERE name=?),
        (SELECT MAX(seq) FROM studio_reviews WHERE name=?)""", (spec["name"], spec["name"])).fetchone()
    payload = json.dumps([list(revisions), spec, expected, review], sort_keys=True).encode()
    return hmac.new(secret, payload, sha256).hexdigest()


def authorize_review(db, secret, spec, expected, product, proof):
    review = candidate(db, product)
    check(not review["blocked"] and type(proof) is str and proof.isascii() and
          hmac.compare_digest(signature(db, secret, spec, expected, review), proof),
          "审核", "内容、部署或审核记录已变化，请重新试跑")
    return review


def record(db, name, review, expected, reason=None, author="admin", reviewer="admin", note="", draft=None):
    draft = draft or {}
    base = review["base"] or {}
    target = review["target"]
    db.execute("""INSERT INTO studio_reviews
        (name, version, sha256, base_version, base_sha, decision, reason, breaking, metric_checked,
         author, reviewer, note, draft_id, draft_revision)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
               (name, target["version"], target["sha256"], base.get("version"), base.get("sha256"),
                "returned" if reason else "approved", reason, review["breaking"], expected is not None,
                author, reviewer, note, draft.get("id"), draft.get("revision")))
