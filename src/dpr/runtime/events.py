"""Separate, bounded-field trace store and per-version health observations."""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import sqlite3

from dpr.contracts import check


class Events:
    def __init__(self, home):
        self.path = home / "events.sqlite"
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS traces(
                    trace_id TEXT PRIMARY KEY, product TEXT, version TEXT, stage TEXT,
                    status TEXT, rule TEXT, duration_ms REAL, observed_at TEXT);
                CREATE TABLE IF NOT EXISTS observations(
                    scope_key TEXT PRIMARY KEY, status TEXT, observed_at TEXT);
            """)

    @staticmethod
    def key(plan, params, binding):
        canonical = json.dumps([plan.product_id, plan.version, binding, params], sort_keys=True)
        return hashlib.sha256(canonical.encode()).hexdigest()

    def record(self, plan, params, result, binding):
        with closing(sqlite3.connect(self.path)) as db, db:
            stamp = datetime.now(timezone.utc).isoformat()
            db.execute("INSERT INTO traces VALUES (?,?,?,?,?,?,?,?)",
                       (result["trace_id"], plan.name, plan.version, result["stage"],
                        result["status"], result.get("rule"), result["duration_ms"], stamp))
            if result["stage"] != "authorization":
                db.execute("INSERT OR REPLACE INTO observations VALUES (?,?,?)",
                           (self.key(plan, params, binding), result["status"], stamp))

    def health(self, plan, params, binding):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT status, observed_at FROM observations WHERE scope_key=?",
                             (self.key(plan, params, binding),)).fetchone()
        status, stamp = row or ("UNKNOWN", None)
        return dict(status="OK", scope=params, observation=status, observed_at=stamp,
                    product=plan.name, version=plan.version)

    def trace(self, trace_id):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM traces WHERE trace_id=?", (trace_id,)).fetchone()
            check(row, "trace", "not found")
            return dict(row)
