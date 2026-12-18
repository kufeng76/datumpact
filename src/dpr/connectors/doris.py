"""Strict single-table, single-statement Doris profile for a scoped event count."""
import re

from dpr.contracts import check
from dpr.contracts.sql import exact_filters, tokens
from .base import remaining
from .wire import Session, metadata, single_row


def compile_scan(plan):
    # Only translate a proven equivalent logical shape. Never drop an extra predicate or quality rule.
    check(len(plan.checks) == 2 and all(r.expected == 0 for r in plan.checks), "Doris", "unsupported rules")
    tables = sorted(plan.schema, key=lambda t: len(plan.schema[t]))
    fact, batch = tables
    fields, manifest = (plan.schema[t] for t in tables)
    shared = fields.keys() & manifest.keys()
    check(len(fields) == 3 and len(manifest) == 4 and len(shared) == 2
          and "dpr_kind" not in fields.keys() | manifest.keys(), "Doris", "unsupported source shape")
    day = next(k for k in shared if fields[k] == "date")
    scope = next(k for k in shared if fields[k] == "string")
    event, = fields.keys() - shared
    extras = {kind: k for k, kind in manifest.items() if k not in shared}
    check(fields[event] == "string" and set(extras) == {"string", "integer"}, "Doris", "unsupported columns")
    state, total = extras["string"], extras["integer"]

    def match(sql, expected):
        keys = [day, scope]
        filters = [f"{day} = :{plan.day}", f"{scope} = :{plan.scope}"]
        for pair in (filters, filters[::-1]):
            text = expected.replace("{filters}", " AND ".join(pair))
            if tokens(sql) == tokens(exact_filters(text, keys, plan.day, plan.scope)):
                return
        check(False, "Doris", "unsupported SQL profile")

    where = " WHERE {filters}"
    projection = ", ".join(col if col == alias else f"{col} AS {alias}"
                           for col, alias in [(state, "state"), (total, "expected_rows")])
    match(plan.manifest, f"SELECT {projection} FROM {batch}" + where)
    match(plan.statement, f"SELECT COUNT(*) AS {plan.column} FROM {fact}" + where)
    match(plan.checks[0].query, f"SELECT COUNT(*) - COUNT(DISTINCT NULLIF(TRIM({event}), '')) FROM {fact}" + where)
    match(plan.checks[1].query, f"SELECT (SELECT COUNT(*) FROM {fact}" + where +
          f") - (SELECT {total} FROM {batch}" + where + ")")
    return f"""SELECT COUNT(IF(dpr_kind='M',1,NULL)) AS dpr_manifests,
        MAX(IF(dpr_kind='M',`{state}`,NULL)), MAX(IF(dpr_kind='M',`{total}`,NULL)),
        COUNT(IF(dpr_kind='D',1,NULL)),
        COUNT(DISTINCT IF(dpr_kind='D',NULLIF(TRIM(`{event}`),''),NULL)),
        COUNT(IF(dpr_kind IS NULL OR dpr_kind NOT IN ('D','M')
                 OR (dpr_kind='D' AND (`{state}` IS NOT NULL OR `{total}` IS NOT NULL))
                 OR (dpr_kind='M' AND `{event}` IS NOT NULL),1,NULL))
        FROM dpr_batch WHERE `{day}`=%s AND `{scope}`=%s"""


def check_grants(grants):
    defaults = {"internal.information_schema: Select_priv", "internal.mysql: Select_priv"}
    check(isinstance(grants.get("DatabasePrivs"), str) and grants.get("Roles") == ""
          and all(k in grants and grants[k] is None for k in ("GlobalPrivs", "CatalogPrivs", "ColPrivs", "ResourcePrivs"))
          and set(grants["DatabasePrivs"].split("; ")) == defaults
          and grants.get("TablePrivs") == "internal.dpr_lab.dpr_batch: Select_priv"
          and grants.get("WorkloadGroupPrivs") == "normal: Usage_priv",
          "Doris", "unexpected reader privileges")


def check_layout(ddl):
    # Only accept the canonical SHOW CREATE shape for this experiment.
    # Quoted comments, extra clauses and key models outside this grammar fail closed.
    shape = (r"(?:CREATE TABLE `DPR_BATCH`\s*\([A-Z0-9_`(),\s]+\)\s*)?"
             r"ENGINE=OLAP\s+DUPLICATE KEY\s*\([A-Z0-9_`,\s]+\)\s+"
             r"DISTRIBUTED BY HASH\s*\([A-Z0-9_`,\s]+\)\s+BUCKETS 1\s+PROPERTIES\s*\(.*\);?")
    check(isinstance(ddl, str) and re.fullmatch(shape, ddl.strip(), re.DOTALL | re.ASCII | re.I),
          "Doris", "requires one duplicate-preserving OLAP tablet")


class Doris(Session):
    def __init__(self, db, plan):
        self.db, self.plan = db, plan
        self.sql = compile_scan(plan)
        self.results = None

    def begin(self, deadline):
        def run(sql):
            return self.command(sql, (), deadline)[1]

        check(single_row(run("SELECT @@version_comment"), 1)[0] == "Doris version doris-2.1.9-rc02-3390475e02",
              "Doris", "unverified FE build")
        labels, grants = self.command("SHOW GRANTS", (), deadline)
        check_grants(dict(zip(labels, single_row(grants, len(labels)))))
        run(f"SET query_timeout={max(1, int(remaining(deadline)))}")
        _, ddl = single_row(run("SHOW CREATE TABLE dpr_batch"), 2)
        check(isinstance(ddl, str), "Doris", "invalid DDL")
        check_layout(ddl.upper())
        types = {name: {"date": "date", "datev2": "date", "varchar": "string", "bigint": "integer"}.get(
            kind.lower().split("(")[0]) for name, kind, *_ in metadata(run("DESC dpr_batch"), 2, (0, 1))}
        expected = {"dpr_kind": "string"}
        for table in self.plan.schema.values():
            expected.update(table)
        check(types == expected, "Doris", "unexpected physical schema")

    def probe(self, deadline):
        rows = self.command("EXPLAIN " + self.sql, ("2020-01-01", "TEST"), deadline)[1]
        explain = "\n".join(str(row[0]) for row in metadata(rows, 1, (0,)))
        check(len(re.findall(r"OlapScanNode", explain, re.I)) == 1, "Doris", "single scan required")

    def read(self, sql, params, deadline):
        remaining(deadline)
        p = self.plan
        args = (params[p.day], params[p.scope])
        if self.results is None:
            self.scope = args
            _, rows = self.command(self.sql, args, deadline)
            n, state, expected, count, unique, invalid = single_row(rows, 6)
            check(all(type(v) is int and v >= 0 for v in (n, count, unique, invalid))
                  and unique <= count and (state is None or type(state) is str),
                  "Doris", "invalid aggregate")
            # An invalid envelope or conflicting manifests fail the common manifest check.
            columns = [] if invalid or n > 1 else ["state", "expected_rows"]
            manifests = [(state, expected)] if n == 1 else []
            self.results = {
                p.manifest: (columns, manifests),
                p.checks[0].query: (["duplicates"], [(count - unique,)]),
                p.checks[1].query: (["difference"], [(count - expected if type(expected) is int else None,)]),
                p.statement: ([p.column], [(count,)]),
            }
        check(self.scope == args, "Doris", "scope changed within a request")
        return self.results[sql]
