"""One request, one deadline, one snapshot. Only a validated metric may leave it."""
from datetime import date
from functools import partial
import sqlite3
from time import monotonic
from uuid import uuid4

from .loader import Plan
from .policy import authorize, business_today
from .sqlite import read as sqlite_read, remaining, snapshot


def _evaluate(plan, read, params, deadline, trace):
    def begin(key):
        if "checks" in trace:
            trace["checks"].append({"id": key, "status": "FAILED"})

    def passed():
        if "checks" in trace:
            trace["checks"][-1]["status"] = "OK"

    trace["stage"] = "manifest"
    begin("manifest")
    columns, rows = read(plan.manifest, params, deadline)
    if columns != ["state", "expected_rows"] or len(rows) > 1:
        return dict(status="CHECK_FAILED", rule="manifest")
    if not rows or rows[0][0] != plan.ready:
        if "checks" in trace:
            trace["checks"][-1]["status"] = "NOT_READY"
        return dict(status="NOT_READY")
    expected = rows[0][1]
    if type(expected) is not int or expected < 0:
        return dict(status="CHECK_FAILED", rule="manifest")

    passed()
    trace["stage"] = "quality"
    for rule in plan.checks:
        begin(rule.name)
        columns, rows = read(rule.query, params, deadline)
        if (len(columns) != 1 or len(rows) != 1 or type(rows[0][0]) not in (int, float)
                or rows[0][0] != rule.expected):
            return dict(status="CHECK_FAILED", rule=rule.name)
        passed()

    trace["stage"] = "query"
    columns, rows = read(plan.statement, params, deadline)
    trace["stage"] = "output"
    begin(plan.row_rule)
    if len(rows) != 1:
        return dict(status="OUTPUT_INVALID", rule=plan.row_rule)
    value = rows[0][0]
    if columns != [plan.column] or type(value) is not int or value < plan.minimum:
        return dict(status="OUTPUT_INVALID")
    passed()
    return dict(status="OK", data={plan.column: value})


def execute(plan: Plan, acquire, params: dict, principal: dict | None,
            today: date | None = None, *, evidence=False) -> dict:
    """acquire(seconds_left) supplies an exclusive connection context manager."""
    start = monotonic()
    deadline = start + plan.timeout
    trace = dict(trace_id=uuid4().hex, product=plan.name, version=plan.version, stage="authorization")
    if evidence:
        trace["checks"] = []
    if isinstance(params, dict):
        params = params.copy()
    denied = authorize(plan, params, principal, today or business_today())
    if denied:
        outcome = dict(status=denied)
    else:
        trace["stage"] = "connection"
        try:
            with acquire(remaining(deadline)) as db:
                if isinstance(db, sqlite3.Connection):
                    with snapshot(db, plan.tables, deadline):
                        outcome = _evaluate(plan, partial(sqlite_read, db), params, deadline, trace)
                else:
                    outcome = _evaluate(plan, db.read, params, deadline, trace)
            remaining(deadline)
        except TimeoutError:
            outcome = dict(status="TIMEOUT")
        except (sqlite3.Error, OSError):
            outcome = dict(status="TIMEOUT" if monotonic() >= deadline else "SOURCE_UNAVAILABLE")
    trace["duration_ms"] = round((monotonic() - start) * 1000, 3)
    return trace | outcome
