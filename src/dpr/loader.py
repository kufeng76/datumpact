"""Compile trusted, local DPS v0.1 drafts for isolated runs."""
from dataclasses import dataclass
from functools import cache
import json
import math
from pathlib import Path
import re
import sqlite3
from uuid import UUID

from jsonschema import Draft201909Validator, FormatChecker
import yaml

from .sql import IDENT, date_check, exact_filters, manifest_table, validate_sql

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
BIND = "runtime.yaml"
ERRORS = dict(INVALID_ARGUMENT=400, UNAUTHENTICATED=401, FORBIDDEN=403, NOT_READY=409,
              CHECK_FAILED=422, OUTPUT_INVALID=500, SOURCE_UNAVAILABLE=503, TIMEOUT=504)


@dataclass(frozen=True)
class Rule:
    name: str
    query: str
    expected: int | float
    generated_date: bool = False


@dataclass(frozen=True)
class Plan:
    name: str
    version: str
    connection: str
    timeout: float
    day: str
    scope: str
    validator: Draft201909Validator
    role: str
    grants: str
    tables: frozenset[str]
    manifest: str
    ready: str
    checks: tuple[Rule, ...]
    statement: str
    column: str
    minimum: int
    row_rule: str
    product_id: str
    status: str
    description: dict
    lineage: dict
    schema: dict


class PackageError(ValueError):
    pass


def check(condition, location, reason="invalid or unsupported value"):
    if not condition:
        raise PackageError(f"{location}: {reason}")


def read(root, file, field):
    check(isinstance(file, str) and file and not Path(file).is_absolute()
          and ".." not in Path(file).parts, field, "expected relative path")
    if isinstance(root, dict):
        check(file in root and not file.startswith("tests/"), field, "missing product file")
        return root[file]
    try:
        path = (root / file).resolve(strict=True)
        check(path.is_relative_to(root) and path.is_file(), field, "outside package")
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError, RuntimeError, ValueError) as exc:
        raise PackageError(f"{field}: inaccessible package file") from exc


class StrictLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        if len(result) != len(node.value) or any(not isinstance(k, str) for k in result):
            raise yaml.YAMLError("duplicate or non-string key")
        return result


@cache
def standard(name):
    schema = json.loads((SCHEMAS / f"{name}.json").read_text(encoding="utf-8"))
    return Draft201909Validator(schema, format_checker=FormatChecker())


def document(root, file, field, spec=None):
    text = read(root, file, field)
    try:
        depth = 0
        for event in yaml.parse(text, Loader=StrictLoader):
            check(not isinstance(event, yaml.events.AliasEvent), file, "YAML aliases unsupported")
            if isinstance(event, yaml.events.CollectionStartEvent):
                depth += 1
                check(depth <= 32, file, "YAML depth limit exceeded")
            elif isinstance(event, yaml.events.CollectionEndEvent):
                depth -= 1
        obj = yaml.load(text, Loader=StrictLoader)
    except PackageError:
        raise
    except (yaml.YAMLError, ValueError, RecursionError) as exc:
        raise PackageError(f"{file}: invalid YAML or duplicate key") from exc
    check(isinstance(obj, dict), file, "expected object")
    if spec:
        error = next(standard(spec).iter_errors(obj), None)
        if error:
            raise PackageError(f"{file} {error.json_path}: violates {spec} {error.validator}")
        api, kind = ("v1.1.0", "DataProduct") if spec == "odps" else ("v3.2.0", "DataContract")
        fixed(obj, file, apiVersion=api, kind=kind)
        check(obj.get("status") in ("draft", "active"), file + " status")
        try:
            UUID(obj["id"])
        except (ValueError, AttributeError, KeyError) as exc:
            raise PackageError(f"{file} id: expected UUID") from exc
        check(isinstance(obj.get("version"), str) and obj["version"], f"{file} version")
    return obj


def fixed(obj, location, **values):
    for key, value in values.items():
        check(obj.get(key) == value, f"{location}.{key}", f"expected {value!r}")


def shape(obj, location, fields):
    check(isinstance(obj, dict), location, "expected mapping")
    difference = set(obj) ^ set(fields.split())
    check(not difference, location, "missing or unsupported fields " + ", ".join(sorted(difference)))


def identifier(value, where):
    check(isinstance(value, str) and IDENT.fullmatch(value), where, "expected identifier")
    return value


def request(b):
    s = b["requestSchema"]
    loc = BIND + " requestSchema"
    shape(s, loc, "type required additionalProperties properties")
    fixed(s, loc, type="object", additionalProperties=False)
    props = s["properties"]
    check(isinstance(props, dict) and len(props) == 2, loc + ".properties")
    for key, field in props.items():
        identifier(key, loc)
        check(isinstance(field, dict), loc + "." + key)
        extra = field.keys() - {"type", "description", "format", "pattern"}
        check(not extra, loc + "." + key, "unsupported " + ", ".join(extra))
        fixed(field, loc + "." + key, type="string")
    days = [key for key, field in props.items() if field.get("format") == "date"]
    check(len(days) == 1, loc + ".format")
    day = days[0]
    scope = b["authorization"]["scope"]
    check(scope in props and scope != day and "format" not in props[scope], BIND + " authorization.scope")
    for keys, where in [(s["required"], loc + ".required"),
                        (b["execution"]["parameters"], BIND + " execution.parameters")]:
        check(isinstance(keys, list) and len(keys) == 2 and set(keys) == props.keys(), where)
    error = next(Draft201909Validator(Draft201909Validator.META_SCHEMA).iter_errors(s), None)
    check(not error, loc, "invalid request schema")
    check(isinstance(props[scope].get("pattern"), str), loc + ".pattern")
    # No unbounded backtracking on client input. Accept a leading character
    # class and a bounded character class for the rest of the identifier.
    pattern = props[scope]["pattern"]
    check("pattern" not in props[day] and len(pattern) <= 128 and
          re.fullmatch(r"\^(?:\[[A-Za-z0-9_-]+\])?\[[A-Za-z0-9_-]+\]\{\d{1,3},\d{1,3}\}\$", pattern),
          loc + ".pattern", "expected bounded character classes")
    re.compile(pattern)
    return day, scope, Draft201909Validator(s, format_checker=FormatChecker())


def binding(root):
    b = document(root, BIND, BIND)
    fields = {
        "product": "file id version", "input": "port contract version",
        "output": "port contract version",
        "execution": "connectionRef mode consistency statement parameters timezone calendar timeoutSeconds",
        "authorization": "role scope allowedFrom default",
        "preflight": "manifest readyState checks failureMode",
        "response": "dataObject checks success errors onError",
        "transports": "rest mcp", "audit": "record exclude",
    }
    shape(b, BIND, "apiVersion kind requestSchema " + " ".join(fields))
    for key, required in fields.items():
        shape(b[key], BIND + " " + key, required)
    fixed(b, BIND, apiVersion="dps/v0.1", kind="QueryBinding")
    execution = b["execution"]
    fixed(execution, BIND + " execution", mode="readOnly", consistency="sameSnapshot",
          timezone="Asia/Shanghai", calendar="closedDaysOnly")
    identifier(execution["connectionRef"], BIND + " execution.connectionRef")
    timeout = execution["timeoutSeconds"]
    check(type(timeout) in (int, float) and 0 < timeout <= 2147483, BIND + " execution.timeoutSeconds")
    auth = b["authorization"]
    fixed(auth, BIND + " authorization", default="deny")
    identifier(auth["role"], BIND + " authorization.role")
    check(auth["allowedFrom"] in ("principal.effectiveDepartments", "principal.effectiveStations"),
          BIND + " authorization.allowedFrom")
    fixed(b["preflight"], BIND + " preflight", failureMode="block")
    identifier(b["preflight"]["readyState"], BIND + " preflight.readyState")
    fixed(b["response"], BIND + " response", success="OK", errors=ERRORS, onError="omitData")
    return b


def contracts(root, b):
    file = b["product"]["file"]
    product = document(root, file, BIND + " product.file", "odps")
    fixed(b["product"], BIND + " product", id=product["id"], version=product["version"])
    name = product.get("name")
    check(isinstance(name, str) and re.fullmatch(r"[A-Za-z_][\w.]*", name), file + " name")
    path = f"/v1/products/{name}"
    fixed(b["transports"], BIND + " transports",
          rest=dict(method="POST", path=path + "/query"),
          mcp=dict(tool="query_product", product_id=name, requestField="parameters"))
    docs = []
    for side in ("input", "output"):
        link = b[side]
        contract = document(root, link["contract"], f"{BIND} {side}.contract", "odcs")
        ports = product.get(side + "Ports", [])
        where = f"{file} {side}Ports"
        check(len(ports) == 1, where, "expected one port")
        check(isinstance(ports[0].get("version"), str) and ports[0]["version"], where + ".version")
        fixed(ports[0], where, name=link["port"], contractId=contract["id"])
        check(contract["version"] == link["version"], f"{BIND} {side}.version")
        docs.append(contract)
    source, result = docs
    check(product["status"] == source["status"] == result["status"], file + " status",
          "mixed product and contract lifecycle")
    check(len({product["id"], source["id"], result["id"]}) == 3, file + " contractId")
    fixed(product["outputPorts"][0], file + " outputPorts", type="query",
          inputContracts=[dict(id=source["id"], version=source["version"])])
    return product, source, result


def rules(doc, file, names, location):
    found = {}
    where = file + " schema.quality"
    check("quality" not in doc, where)
    for obj in doc["schema"]:
        check(not any("quality" in p for p in obj["properties"]), where)
        for rule in obj.get("quality", []):
            key = identifier(rule.get("id"), where)
            check(key not in found and key != "manifest", where, "duplicate or reserved rule ID")
            found[key] = rule
    check(isinstance(names, list) and names and len(names) == len(found)
          and set(names) == found.keys(), location, "checks must cover all rule IDs once")
    return [found[key] for key in names]


def output(b, result):
    file = b["output"]["contract"]
    roles = result.get("roles", [])
    check(len(roles) == 1, file + " roles")
    fixed(roles[0], file + " roles", role=b["authorization"]["role"], access="read")
    check(len(result["schema"]) == 1, file + " schema")
    obj = result["schema"][0]
    fixed(obj, file + " schema", name=b["response"]["dataObject"], logicalType="object")
    check(len(obj["properties"]) == 1, file + " schema.properties")
    col = obj["properties"][0]
    fixed(col, file + " properties", logicalType="integer", required=True)
    options = col.get("logicalTypeOptions", {})
    minimum = options.get("minimum")
    check(type(minimum) is int and minimum >= 0 and options.keys() <= {"minimum", "format"}
          and options.get("format", "i64") == "i64", file + " properties.logicalTypeOptions.minimum")
    checks = rules(result, file, b["response"]["checks"], BIND + " response.checks")
    check(len(checks) == 1, file + " quality")
    fixed(checks[0], file + " quality", type="library", metric="rowCount", mustBe=1)
    check(not {"arguments", "rule"} & checks[0].keys(), file + " quality", "unsupported library options")
    return identifier(col.get("name"), file + " properties.name"), minimum, checks[0]["id"]


def compile_draft(folder: Path) -> Plan:
    """Only for validation and explicit trial runs. Never open the source here."""
    plan = compile_package(Path(folder).resolve())
    check(plan.status == "draft", "product status", "expected draft for isolated demo")
    return plan


def compile_package(root) -> Plan:
    try:
        b = binding(root)
        day, scope, validator = request(b)
        audit = b["audit"]
        check(set(audit["exclude"]) == {"credentials", "raw_rows"} and
              set(audit["record"]) == {"trace_id", "principal_id", "product_id", "product_version",
                                       day, scope, "status", "duration_ms"}, BIND + " audit")
        product, source, result = contracts(root, b)
        column, minimum, row_rule = output(b, result)
        pre, execution, auth = b["preflight"], b["execution"], b["authorization"]
        file = b["input"]["contract"]
        tables = {}
        for obj in source["schema"]:
            fixed(obj, file + " schema", logicalType="object", physicalType="table")
            table = identifier(obj["name"], file + " schema.name").lower()
            cols = {identifier(c["name"], file + " properties.name").lower(): c["logicalType"]
                    for c in obj["properties"]}
            check(table not in tables and len(cols) == len(obj["properties"]), file + " schema",
                  "duplicate table or column")
            tables[table] = cols
        check(len(tables) == 2, file + " schema", "expected fact and manifest tables")
        first, second = tables.values()
        shared = first.keys() & second.keys()
        keys = []
        for kind in ("date", "string"):
            candidates = [c for c in shared if all(t[c] == kind for t in tables.values())]
            check(len(candidates) == 1, file + " schema", "ambiguous shared date or scope")
            keys.append(candidates[0])
        try:
            manifest = manifest_table(pre["manifest"], tables)
        except (IndexError, ValueError, TypeError) as exc:
            raise PackageError(f"{BIND} preflight.manifest: invalid table or SQL") from exc
        fact, = tables.keys() - {manifest}
        origins = result["schema"][0]["properties"][0].get("transformSourceObjects", [fact])
        check(origins == [fact], b["output"]["contract"] + " properties.transformSourceObjects")

        def validate(sql, where, kind, alias=None):
            try:
                return validate_sql(sql, tables, keys, day, scope, fact, manifest,
                                    kind=kind, column=alias)
            except (TypeError, ValueError, IndexError, sqlite3.Error) as exc:
                raise PackageError(f"{where}: {exc}") from exc

        def scoped(sql):
            return exact_filters(sql, keys, day, scope)

        total = validate(pre["manifest"], BIND + " preflight.manifest", "manifest")
        checks = []
        reconciled = False
        for rule in rules(source, file, pre["checks"], BIND + " preflight.checks"):
            where = f"{file} schema.quality.{rule['id']}"
            check(rule["id"] != row_rule, where, "duplicate output rule ID")
            fixed(rule, where, type="sql")
            value = rule.get("mustBe")
            check(type(value) in (int, float) and math.isfinite(value), where + ".mustBe")
            if validate(rule.get("query"), where + ".query", "quality", total):
                check(value == 0, where + ".mustBe")
                reconciled = True
            checks.append(Rule(rule["id"], scoped(rule["query"]), value))
        check(reconciled, file + " quality", "missing independent reconciliation")
        for field, logical_type in tables[fact].items():
            if logical_type == "date" and field != keys[0]:
                query = scoped(date_check(fact, field, keys, day, scope))
                checks.append(Rule(f"{fact}.{field}.date", query, 0, generated_date=True))
        statement = read(root, execution["statement"], BIND + " execution.statement")
        validate(statement, execution["statement"] + " execution.statement", "statement", column)
        return Plan(product["name"], product["version"], execution["connectionRef"],
                    execution["timeoutSeconds"], day, scope, validator, auth["role"],
                    auth["allowedFrom"].split(".")[1], frozenset(tables), scoped(pre["manifest"]),
                    pre["readyState"], tuple(checks), scoped(statement), column, minimum, row_rule,
                    product["id"], product["status"],
                    {k: v for k, v in product.get("description", {}).items()
                     if k in ("purpose", "usage", "limitations") and isinstance(v, str)},
                    dict(input=source["id"], input_version=source["version"],
                         output=result["id"], output_version=result["version"]), tables)
    except PackageError:
        raise
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, re.error,
            OverflowError, OSError, RecursionError) as exc:
        raise PackageError(f"{BIND} package: malformed field ({type(exc).__name__})") from exc
