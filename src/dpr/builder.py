"""Compile a bounded COUNT query plus independently supplied CSV evidence into DPS."""
from contextlib import closing
import csv
from dataclasses import dataclass
from datetime import date
from io import BytesIO, StringIO
import re
import sqlite3
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZipFile

import yaml

from .demo import EXAMPLES, EXAMPLES_BY_NAME
from .executor import execute
from .loader import ERRORS, PackageError, Plan, check, compile_package
from .preflight import check_statement
from .sql import split_top, tokens

PROFILES = {"project": "project.overdue_count", "station": "traffic.station_daily_volume"}
FIELDS = {"profile", "name", "version", "purpose", "unique", "day", "scope", "sql", "ddl",
          "csv", "manifest", "confirmed", "ready"}
IDENT = r"[A-Za-z_][A-Za-z_0-9]{0,62}"
TYPES = {"DATE": "date", "TEXT": "string", "INTEGER": "integer"}
BATCH = "dpr_manifest"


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


def schema(ddl):
    # Parse declarations as data. Never send a submitted DDL string to SQLite.
    match = re.fullmatch(rf"\s*CREATE\s+TABLE\s+({IDENT})\s*\(([^()]+)\)\s*;?\s*",
                         ddl, re.I | re.ASCII)
    check(match, "DDL", "仅支持单条 CREATE TABLE，列类型为 DATE、TEXT 或 INTEGER")
    table = match[1].lower()
    check(table != BATCH and not table.startswith("sqlite_"), "DDL", "表名保留")
    columns = {}
    for part in match[2].split(","):
        col = re.fullmatch(rf"\s*({IDENT})\s+(DATE|TEXT|INTEGER)(\s+NOT\s+NULL)?\s*",
                           part, re.I | re.ASCII)
        check(col and len(columns) < 32 and col[1].lower() not in columns, "DDL", "字段无效、重复或超过 32 列")
        columns[col[1].lower()] = (col[2].upper(), bool(col[3]))
    return table, columns


def inspect_sql(sql, ddl):
    for label, text in (("SQL", sql), ("DDL", ddl)):
        check(isinstance(text, str) and len(text) <= 8192 and "\x00" not in text,
              label, "请使用不超过 8192 字符的文本")
    table, cols = schema(ddl)
    try:
        words = tokens(sql, preserve_case=True)
        lower = [w.lower() for w in words]
        check(lower[:6] == ["select", "count", "(", "*", ")", "as"] and
              lower[7:10] == ["from", table, "where"] and re.fullmatch(IDENT, words[6]),
              "SQL", "仅支持 SQLite 的 SELECT COUNT(*) AS 指标 FROM 单表 WHERE 条件")
        check("join" not in lower and "group" not in lower and lower.count("select") == 1,
              "SQL", "暂不支持 JOIN、分组或子查询，请先评估上游预处理")
        keys = {}
        for term in split_top([w if w.startswith(":") else w.lower() for w in words[10:]], "and"):
            if len(term) == 3 and term[1] == "=" and term[2].startswith(":"):
                key = term[0].lower()
                kind = cols[key][0]
                check(kind in ("DATE", "TEXT") and kind not in keys, "SQL", "范围或日期映射不唯一")
                keys[kind] = (key, term[2][1:])
        day, scope = keys["DATE"], keys["TEXT"]
        check(day[1] != scope[1] and not {day[0], scope[0]} & {"state", "expected_rows"},
              "SQL", "日期和范围须独立绑定，清单字段不可重名")
        check_statement(sql, table, {c: TYPES[t] for c, (t, _) in cols.items()},
                        words[6], day, scope, BATCH)
        return table, cols, words[6], day, scope
    except PackageError:
        raise
    except ValueError as exc:
        raise PackageError("SQL: 请使用单条 SELECT、配对括号和支持的字符。") from exc
    except (IndexError, KeyError) as exc:
        raise PackageError("SQL: 仅支持 SQLite 命名参数，须分别绑定 DATE 业务日和 TEXT 范围") from exc


def parse_csv(text, columns, label):
    try:
        reader = csv.reader(StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
        check(next(reader, None) == list(columns), label, "表头须与字段顺序一致")
        rows = []
        for values in reader:
            check(len(values) == len(columns) and len(rows) < 5000, label, "列数不符或超过 5000 行")
            row = []
            for (field, (kind, required)), value in zip(columns.items(), values):
                check(len(value) <= 512 and (value or not required) and "\0" not in value,
                      label, f"第 {reader.line_num} 行 {field} 无效")
                if value and kind == "DATE":
                    check(date.fromisoformat(value).isoformat() == value, label, "日期须为 YYYY-MM-DD")
                if value and kind == "INTEGER":
                    check(re.fullmatch(r"-?[0-9]{1,18}", value), label, "需要整数")
                    row.append(int(value))
                else:
                    row.append(value or None)
            rows.append(row)
        return rows
    except PackageError:
        raise
    except (ValueError, csv.Error) as exc:
        raise PackageError(f"{label}: 日期或 CSV 格式错误") from exc


@dataclass
class Product:
    files: dict[str, str]
    plan: Plan
    params: dict
    datasets: dict
    principal: dict

    def archive(self):
        out = BytesIO()
        with ZipFile(out, "w") as archive:
            for name, text in self.files.items():
                archive.writestr(name, text)
        return out.getvalue()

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
        return execute(self.plan, lambda _: self.provision(), self.params, self.principal, date(2026, 12, 17), evidence=True)


def build(spec, *, active=False):
    check(isinstance(spec, dict) and spec.keys() == FIELDS and spec["confirmed"] is True and
          all(type(spec[k]) is str for k in FIELDS - {"confirmed"}), "表单", "请确认业务口径与独立清单依据")
    for k in FIELDS - {"confirmed"}:
        limit = 512000 if k in ("csv", "manifest") else 8192 if k in ("sql", "ddl") else 256
        check(len(spec[k]) <= limit and "\x00" not in spec[k], k, "输入过长或包含空字符")
    name, version, profile = spec["name"], spec["version"], spec["profile"]
    check(profile in PROFILES and name not in EXAMPLES_BY_NAME and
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
    rows = parse_csv(spec["csv"], cols, "数据 CSV")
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
