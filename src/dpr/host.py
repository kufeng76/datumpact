"""Local administration boundary. Never accept a source path from a package or client."""
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import sqlite3
from time import monotonic

from .artifacts import digest, verify
from .catalog import Catalog
from .executor import execute
from .loader import PackageError, check
from .sqlite import snapshot


class Host:
    def __init__(self, home, today=None):
        self.catalog = Catalog(home)
        self.today = today
        self.config = json.loads((self.catalog.home / "host.json").read_text())
        check(isinstance(self.config, dict) and isinstance(self.config.get("sources"), dict)
              and isinstance(self.config.get("identities"), dict), "host.json", "invalid host")

        if today is None and "demo_today" in self.config:
            self.today = date.fromisoformat(self.config["demo_today"])

    def binding(self, plan):
        source = self.config["sources"].get(plan.connection)
        check(isinstance(source, dict) and source.get("product") == plan.name
              and source.get("role") == plan.role and source.get("grants") == plan.grants
              and set(source.get("tables", [])) == plan.tables, "host", "unapproved binding")
        if "driver" in source:
            from .remote import validate_binding
            validate_binding(plan, source)
        else:
            check(Path(source.get("path", "")).is_absolute(), "host", "unapproved source")
        return digest(json.dumps(source, sort_keys=True).encode())

    def acquire(self, plan, seconds):
        self.binding(plan)
        source = self.config["sources"][plan.connection]
        if "driver" in source:
            from .remote import acquire
            return acquire(plan, source, seconds)
        path = Path(source["path"])
        return closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=seconds))

    def probe(self, plan):
        """Prepare every statement under driver policy without reading result rows."""
        try:
            deadline = monotonic() + plan.timeout
            if "driver" in self.config["sources"][plan.connection]:
                with self.acquire(plan, plan.timeout) as session:
                    session.probe(deadline)
                return
            with self.acquire(plan, plan.timeout) as db, snapshot(db, plan.tables, deadline):
                for sql in [plan.manifest, *(r.query for r in plan.checks), plan.statement]:
                    db.execute("EXPLAIN " + sql, {plan.day: None, plan.scope: None}).close()
        except (sqlite3.Error, OSError) as exc:
            raise PackageError("host: source capability check failed") from exc

    def resolve(self, name, *, permitted=lambda plan: True):
        with self.catalog.connect() as db:
            row = db.execute("""SELECT * FROM live JOIN packages USING(name,sha256)
                                WHERE name=?""", (name,)).fetchone()
        if row is None:
            return None
        plan = verify(row["artifact"], row["sha256"])
        if not permitted(plan):
            return None
        check(plan.status == "active" and plan.name == name and self.binding(plan) == row["binding"],
              "deployment", "inactive or changed binding")
        return plan

    @staticmethod
    def package(db, sha):
        row = db.execute("SELECT artifact FROM packages WHERE sha256=?", (sha,)).fetchone()
        check(row, "package", "unknown digest")
        return verify(row["artifact"], sha)

    def trial(self, sha, params, principal):
        with self.catalog.connect() as db:
            plan = self.package(db, sha)
        binding = self.binding(plan)
        result = execute(plan, lambda t: self.acquire(plan, t), params, principal, self.today)
        with self.catalog.connect(True) as db:
            db.execute("DELETE FROM reviews WHERE sha256=?", (sha,))
            if result["status"] == "OK":
                db.execute("INSERT INTO reviews(sha256,binding) VALUES (?,?)", (sha, binding))
        return result

    def approve(self, sha):
        with self.catalog.connect(True) as db:
            plan = self.package(db, sha)
            check(plan.status == "active", "review", "draft is trial-only")
            changed = db.execute("""UPDATE reviews SET approved=1,approved_at=CURRENT_TIMESTAMP
                                    WHERE sha256=? AND binding=?""", (sha, self.binding(plan)))
            check(changed.rowcount, "review", "successful trial required")

    def _switch(self, db, sha, action):
        plan = self.package(db, sha)
        binding = self.binding(plan)
        check(plan.status == "active" and db.execute(
            "SELECT 1 FROM reviews WHERE sha256=? AND approved=1 AND binding=?",
            (sha, binding)).fetchone(), "deployment", "successful trial and approval required")
        if action == "rollback":
            row = db.execute("SELECT sha256 FROM live WHERE name=?", (plan.name,)).fetchone()
            if row:
                current = self.package(db, row["sha256"])
                check(current.validator.schema == plan.validator.schema and
                      (current.column, current.minimum, current.role, current.grants) ==
                      (plan.column, plan.minimum, plan.role, plan.grants),
                      "rollback", "incompatible request, output or authorization")
        self.probe(plan)
        db.execute("INSERT OR REPLACE INTO live VALUES (?,?,?)", (plan.name, sha, binding))
        db.execute("INSERT INTO changes(name,sha256,action) VALUES (?,?,?)", (plan.name, sha, action))

    def activate(self, sha):
        with self.catalog.connect(True) as db:
            self._switch(db, sha, "activate")

    def disable(self, name):
        with self.catalog.connect(True) as db:
            check(db.execute("DELETE FROM live WHERE name=?", (name,)).rowcount,
                  "deployment", "no active version")
            db.execute("INSERT INTO changes(name,action) VALUES (?, 'disable')", (name,))

    def rollback(self, name):
        with self.catalog.connect(True) as db:
            row = db.execute("""SELECT sha256 FROM changes WHERE name=? AND sha256 IS NOT NULL
                AND sha256 NOT IN (SELECT sha256 FROM live WHERE name=?) ORDER BY seq DESC LIMIT 1""",
                             (name, name)).fetchone()
            check(row, "rollback", "no previous version")
            self._switch(db, row["sha256"], "rollback")
