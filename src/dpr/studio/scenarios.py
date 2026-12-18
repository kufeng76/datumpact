"""Isolated contract probes and deterministic repair hints for Studio COUNT drafts."""
from dataclasses import replace
from datetime import timedelta

from dpr.authoring.builder import SANDBOX_TODAY
from dpr.authoring.inputs import BATCH
from dpr.contracts import check
from dpr.contracts.artifacts import digest, serialize
from dpr.runtime.policy import authorize


def probes(product):
    """Generate new synthetic fixtures from the schema, never from submitted rows or totals."""
    plan = product.plan
    fact, = plan.tables - {BATCH}
    cols, _ = product.datasets[fact]
    manifest, _ = product.datasets[BATCH]
    _, scope, _, _ = manifest
    key = product.principal[plan.grants][0]
    when = (SANDBOX_TODAY - timedelta(days=1)).isoformat()
    params = {plan.day: when, plan.scope: key}
    ready = [when, key, plan.ready, 0]
    values = {"DATE": when, "TEXT": "probe", "INTEGER": 1}
    row = [key if field == scope else values[kind] for field, (kind, _) in cols.items()]
    pending = "WAIT" if plan.ready != "WAIT" else "PENDING"

    def fixture(rows, batches):
        return replace(product, params=params, datasets={fact: (cols, rows), BATCH: (manifest, batches)})

    empty = fixture([], [ready])
    yield "zero", "空批次为零", empty, "OK", None, "output"
    yield "missing", "缺少清单", fixture([], []), "NOT_READY", None, "manifest"
    yield "pending", "尚未就绪", fixture([], [[when, key, pending, 0]]), "NOT_READY", None, "manifest"
    yield "conflict", "清单冲突", fixture([], [ready, ready]), "CHECK_FAILED", "manifest", "manifest"
    duplicate = fixture([row, row], [[when, key, plan.ready, 2]])
    yield "duplicate", "唯一键重复", duplicate, "CHECK_FAILED", "uniqueRows", "quality"
    mismatch = fixture([], [[when, key, plan.ready, 1]])
    yield "mismatch", "数量不符", mismatch, "CHECK_FAILED", "reconcile", "quality"
    denied = replace(empty, principal=product.principal | {plan.grants: ["OUT_OF_SCOPE"]})
    yield "forbidden", "范围越权", denied, "FORBIDDEN", None, "authorization"
    yield "anonymous", "未认证", replace(empty, principal=None), "UNAUTHENTICATED", None, "authorization"
    current = replace(empty, params=params | {plan.day: SANDBOX_TODAY.isoformat()})
    yield "openDay", "业务日未结束", current, "INVALID_ARGUMENT", None, "authorization"


def run_suite(product, result, expected):
    cases = []
    for key, title, isolated, status, rule, stage in probes(product):
        observed = isolated.preview()
        correct = (observed.get("data") == {product.plan.column: 0} and
                   type(observed["data"][product.plan.column]) is int
                   if status == "OK" else "data" not in observed)
        passed = (observed["status"] == status and observed.get("rule") == rule
                  and observed["stage"] == stage and correct)
        cases.append(dict(id=key, title=title, expected=status, observed=observed["status"],
                          expected_rule=rule, rule=observed.get("rule"), stage=observed["stage"], passed=passed))
    if expected is not None:
        ok = result["status"] == "OK"
        match = ok and result["data"][product.plan.column] == expected
        cases.append(dict(id="metric", title="业务预期值", expected="MATCH",
                          observed=("MATCH" if match else "MISMATCH") if ok else "BLOCKED",
                          passed=match))
    return dict(product=product.plan.name, version=product.plan.version, cases=cases,
                passed=all(c["passed"] for c in cases))


# Each suggestion only routes back to an editor. Never substitute a count or change a grant.
HINTS = {
    "missing": ("未找到对应批次", "核对业务日与范围，补充独立来源的批次清单。", "manifest"),
    "pending": ("批次尚未就绪", "核对上游发布状态和契约约定，等待批次就绪后重新导入清单。", "manifest"),
    "manifest": ("清单冲突或应到数无效", "请上游核实同日同范围仅有一条清单，且应到数是非负整数。", "manifest"),
    "uniqueRows": ("唯一键重复或为空", "核对业务唯一键和样本中的空值、重复记录，再从来源重新导入。", "csv"),
    "reconcile": ("批次数量不一致", "对账覆盖过滤前的整个批次。核实漏传或补传，请勿根据样本修改应到数。", "csv"),
    "forbidden": ("试跑范围未授权", "核对当前沙箱身份的授权范围。修改查询条件不能扩大权限。", "scope"),
    "invalid_argument": ("日期或范围格式无效", "使用已结束的业务日和合法范围编码。", "day"),
    "metric": ("与业务预期不一致", "对照独立业务基准，检查 SQL 过滤条件、样本与统计口径。", "expected"),
    "suite": ("隔离测试未通过", "查看期望状态、实际阶段及规则，检查契约与执行器后重新试跑。", "sql"),
}


def diagnose(product, result):
    plan, params = product.plan, product.params
    code = result.get("rule") or result["status"].lower()
    patch = {}
    if code == "not_ready":
        rows = product.datasets[BATCH][1]
        code = "pending" if any(r[:2] == [params[plan.day], params[plan.scope]] for r in rows) else "missing"
    if code == "invalid_argument":
        day = params[plan.day].strip().replace("/", "-")
        scope = params[plan.scope].strip()
        if not authorize(plan, {plan.day: day, plan.scope: scope}, product.principal, SANDBOX_TODAY):
            if day != params[plan.day]:
                patch["day"] = day
            if scope != params[plan.scope]:
                patch["scope"] = scope
    title, hint, field = HINTS.get(code, ("试跑未通过", "检查输入、数据源及输出契约后重新试跑。", "sql"))
    return dict(code=code, title=title, hint=hint, field=field, patch=patch)


def evaluate(product, expected):
    check(expected is None or type(expected) is int and 0 <= expected <= 5000,
          "业务预期", "请填写 0 到 5000 的整数或留空")
    result = product.preview()
    suite = run_suite(product, result, expected)
    if result["status"] == "OK" and not suite["passed"]:
        result.pop("data")
        rule = next(c["id"] for c in suite["cases"] if not c["passed"])
        result.update(status="CHECK_FAILED", stage="tests", rule="metric" if rule == "metric" else "suite")
        result["checks"].append(dict(id=result["rule"], status="FAILED"))
    suite["trial"] = {k: result[k] for k in ("status", "stage", "rule") if k in result}
    suite["draft_sha256"] = digest(serialize(product.files))
    diagnosis = None if result["status"] == "OK" else diagnose(product, result)
    return dict(result=result, params=product.params, files=product.files, suite=suite, diagnosis=diagnosis)
