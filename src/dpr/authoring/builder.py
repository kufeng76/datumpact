"""Compile a bounded COUNT query plus independently supplied CSV evidence into DPS."""
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from io import BytesIO
import re
import sqlite3
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZipFile

import yaml

from dpr.contracts import ERRORS, Plan, check, compile_package
from dpr.demo import EXAMPLES, EXAMPLES_BY_NAME
from dpr.runtime import execute
from .inputs import BATCH, IDENT, check_text, inspect_sql, parse_csv

PROFILES = {"project": "project.overdue_count", "station": "traffic.station_daily_volume"}
FIELDS = {"profile", "name", "version", "purpose", "unique", "day", "scope", "sql", "ddl",
          "csv", "manifest", "confirmed", "ready"}
TYPES = {"DATE": "date", "TEXT": "string", "INTEGER": "integer"}
SANDBOX_TODAY = date(2026, 12, 17)


def sample(profile):
    check(profile in PROFILES, "profile")
    example = EXAMPLES_BY_NAME[PROFILES[profile]]
    folder = EXAMPLES / "wizard" / profile
    project = profile == "project"
    return dict(profile=profile, version="1.0.0", name="sandbox." + ("overdue" if project else "volume"),
                purpose="部门延期项目数" if project else "收费站通行车次",
                sql=(EXAMPLES / example.directory / "query.sql").read_text(),
                ddl=(folder / "schema.sql").read_text(), csv=(folder / "rows.csv").read_text(),
                manifest=(folder / "manifest.csv").read_text(), unique="project_id" if project else "event_id",
                ready="READY" if project else "PUBLISHED", day="2026-12-16",
                scope=example.scenarios[0], confirmed=True)


def archive_files(files):
    out = BytesIO()
    with ZipFile(out, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return out.getvalue()


@dataclass
class Product:
    files: dict[str, str]
    plan: Plan
    params: dict
    datasets: dict
    principal: dict

    def archive(self):
        return archive_files(self.files)

    def provision(self, path=":memory:"):
        # Only for a new console-owned synthetic database. Identifiers come from schema().
        db = sqlite3.connect(path)
        try:
            with db:
                for table, (cols, rows) in self.datasets.items():
                    decl = ", ".join(f'"{c}" {t}' for c, (t, _) in cols.items())
                    markers = ",".join("?" for _ in cols)
                    db.execute(f'CREATE TABLE "{table}" ({decl})')
                    db.executemany(f'INSERT INTO "{table}" VALUES ({markers})', rows)
            return closing(db)
        except Exception:
            db.close()
            raise

    def preview(self):
        return execute(self.plan, lambda _: self.provision(), self.params, self.principal, SANDBOX_TODAY, evidence=True)


def validate_form(spec):
    check(isinstance(spec, dict) and spec.keys() == FIELDS and type(spec["confirmed"]) is bool,
          "表单", "需要完整的编辑字段")
    for k in FIELDS - {"confirmed"}:
        limit = 512000 if k in ("csv", "manifest") else 8192 if k in ("sql", "ddl") else 256
        check_text(spec[k], k, limit)
    check(spec["profile"] in PROFILES, "profile", "请选择沙箱授权类型")


def propose(sql, ddl, profile, unique="", *, name="", version="1.0.0", purpose="", ready="READY"):
    """Compile a suggestion without a source, approval, evidence or deployment capability."""
    table, cols, output, day, scope = inspect_sql(sql, ddl)
    candidates = [k for k, (kind, _) in cols.items()
                  if k not in (day[0], scope[0]) and kind in ("TEXT", "INTEGER")]
    if not unique:
        preferred = [k for k in candidates if k == "id" or k.endswith("_id")]
        choices = preferred or candidates
        check(len(choices) == 1, "唯一键", "请指定独立记录键，可选字段 " + ", ".join(candidates))
        unique = choices[0]
    alias = output.lower()
    if not alias[0].isalpha():
        alias = "count" + alias
    spec = dict(profile=profile, name=name or "sandbox." + alias[:49], version=version,
                purpose=purpose or f"{table} · {output} 记录数", sql=sql, ddl=ddl, unique=unique,
                day="", scope="", csv="", manifest="", confirmed=False, ready=ready)
    validate_form(spec)
    return dict(spec=spec, files=_compile(spec, active=False).files)


def build(spec, *, active=False):
    validate_form(spec)
    check(spec["confirmed"], "表单", "请确认业务口径与独立清单依据")
    return _compile(spec, active=active)


def _compile(spec, *, active):
    name, version, profile = spec["name"], spec["version"], spec["profile"]
    check(name not in EXAMPLES_BY_NAME and
          re.fullmatch(r"[a-z][a-z0-9_]{0,30}\.[a-z][a-z0-9_]{0,48}", name),
          "name", "使用两段英文标识，例如 sandbox.volume，内置名称保留")
    check(re.fullmatch(r"[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}", version), "version", "版本格式为 1.0.0")
    check(spec["purpose"].strip() and re.fullmatch(IDENT, spec["ready"]), "口径或就绪状态")
    table, cols, output, (day, d), (scope, s) = inspect_sql(spec["sql"], spec["ddl"])
    key = spec["unique"].lower()
    check(key in cols and key not in (day, scope) and cols[key][0] in ("TEXT", "INTEGER"),
          "unique", "请选择独立的文本或整数唯一键")
    batch_cols = {day: ("DATE", True), scope: ("TEXT", True), "state": ("TEXT", True),
                  "expected_rows": ("INTEGER", True)}
    rows = parse_csv(spec["csv"], cols, "数据 CSV") if spec["confirmed"] else []
    batches = parse_csv(spec["manifest"], batch_cols, "独立清单") if spec["manifest"].strip() else []
    principal = EXAMPLES_BY_NAME[PROFILES[profile]].principal
    role = principal["roles"][0]
    grants = next(k for k in principal if k.startswith("effective"))
    status = "active" if active else "draft"
    product_id, source_id, output_id = (str(uuid5(NAMESPACE_URL, f"dpr:{name}:{part}"))
                                       for part in ("product", "source", "output"))
    base = dict(version=version, status=status, domain=name.split(".")[0])
    product = dict(**base, kind="DataProduct", apiVersion="v1.1.0", id=product_id, name=name,
                   description=dict(purpose=spec["purpose"], limitations="仅限本地样本与已确认范围"),
                   inputPorts=[dict(name="snapshot", contractId=source_id, version=version)],
                   outputPorts=[dict(name="metric", type="query", contractId=output_id, version=version,
                                     inputContracts=[dict(id=source_id, version=version)])])
    where = f"{day} = :{d} AND {scope} = :{s}"
    rules = [
        dict(id="uniqueRows", type="sql", mustBe=0, dimension="uniqueness",
             query=f"SELECT COUNT(*) - COUNT(DISTINCT NULLIF(TRIM({key}), '')) FROM {table} WHERE {where}"),
        dict(id="reconcile", type="sql", mustBe=0, dimension="completeness",
             query=f"SELECT (SELECT COUNT(*) FROM {table} WHERE {where}) "
                   f"- (SELECT expected_rows FROM {BATCH} WHERE {where})"),
    ]
    def source_object(obj, fields):
        return dict(name=obj, physicalType="table", logicalType="object", properties=[
            dict(name=k, logicalType=TYPES[t], required=required) for k, (t, required) in fields.items()])

    contract = dict(**base, kind="DataContract", apiVersion="v3.2.0")
    source = dict(**contract, name=name + ".source", id=source_id,
                  schema=[dict(source_object(table, cols), quality=rules), source_object(BATCH, batch_cols)])
    metric = dict(name=output, logicalType="integer", logicalTypeOptions={"minimum": 0, "format": "i64"},
                  required=True, transformSourceObjects=[table], semanticType="measure")
    result = dict(**contract, name=name + ".result", id=output_id, roles=[dict(role=role, access="read")],
                  schema=[dict(name="metric", logicalType="object", properties=[metric],
                               quality=[dict(id="oneMetric", type="library", metric="rowCount", mustBe=1)])])
    binding = dict(
        apiVersion="dps/v0.1", kind="QueryBinding",
        product=dict(file="product.odps.yaml", id=product_id, version=version),
        input=dict(port="snapshot", contract="contracts/source.odcs.yaml", version=version),
        output=dict(port="metric", contract="contracts/result.odcs.yaml", version=version),
        requestSchema=dict(type="object", required=[d, s], additionalProperties=False,
                           properties={d: dict(type="string", format="date"),
                                       s: dict(type="string", pattern="^[A-Z][A-Z0-9_-]{0,31}$")}),
        execution=dict(mode="readOnly", consistency="sameSnapshot", parameters=[d, s], statement="query.sql",
                       connectionRef="local_" + product_id.replace("-", "") + "_" + version.replace(".", "_"),
                       timezone="Asia/Shanghai", calendar="closedDaysOnly", timeoutSeconds=5),
        authorization=dict(role=role, scope=s, allowedFrom="principal." + grants, default="deny"),
        preflight=dict(manifest=f"SELECT state, expected_rows FROM {BATCH} WHERE {where}",
                       readyState=spec["ready"], checks=[r["id"] for r in rules], failureMode="block"),
        response=dict(dataObject="metric", checks=["oneMetric"], success="OK", errors=ERRORS, onError="omitData"),
        transports=dict(rest=dict(method="POST", path=f"/v1/products/{name}/query"),
                        mcp=dict(tool="query_product", product_id=name, requestField="parameters")),
        audit=dict(record=["trace_id", "principal_id", "product_id", "product_version", d, s, "status", "duration_ms"],
                   exclude=["credentials", "raw_rows"]))
    docs = {"runtime.yaml": binding, "product.odps.yaml": product,
            "contracts/source.odcs.yaml": source, "contracts/result.odcs.yaml": result}
    files = {file: yaml.safe_dump(obj, allow_unicode=True, sort_keys=False) for file, obj in docs.items()}
    files["query.sql"] = spec["sql"]
    return Product(files, compile_package(files), {d: spec["day"], s: spec["scope"]},
                   {table: (cols, rows), BATCH: (batch_cols, batches)}, principal)
