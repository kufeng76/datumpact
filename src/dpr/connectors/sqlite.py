"""Exclusive use of an idle host connection for one cancellable read transaction."""
from contextlib import closing, contextmanager
import sqlite3
from time import monotonic, sleep

from dpr.contracts.sql import FUNCTIONS
from .base import remaining


@contextmanager
def snapshot(db: sqlite3.Connection, tables: frozenset[str], deadline: float):
    def permit(action, first, second, database, origin):
        if origin is None:
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and database in ("main", None) and first.lower() in tables:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and (second.lower() in FUNCTIONS or second.lower() == "date"):
                return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    remaining(deadline)
    if db.in_transaction:
        raise sqlite3.OperationalError("connection already in use")
    busy = db.execute("PRAGMA busy_timeout").fetchone()[0]
    readonly = db.execute("PRAGMA query_only").fetchone()[0]
    try:
        # Lock waits do not call SQLite's progress handler. Retry within the same budget.
        db.execute("PRAGMA busy_timeout=0")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        db.set_authorizer(permit)
        db.set_progress_handler(lambda: monotonic() >= deadline, 500)
        yield
        remaining(deadline)
    except sqlite3.Error as exc:
        if monotonic() >= deadline:
            raise TimeoutError from exc
        raise
    finally:
        db.set_progress_handler(None, 0)
        db.set_authorizer(None)
        if db.in_transaction:
            db.execute("ROLLBACK")
        db.execute(f"PRAGMA query_only={int(readonly)}")
        db.execute(f"PRAGMA busy_timeout={int(busy)}")


def read(db, sql, params, deadline):
    while True:
        remaining(deadline)
        try:
            with closing(db.execute(sql, params)) as cursor:
                columns = [field[0] for field in cursor.description]
                rows = cursor.fetchmany(2)
            remaining(deadline)
            return columns, rows
        except sqlite3.OperationalError as exc:
            if getattr(exc, "sqlite_errorcode", None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            sleep(min(0.005, remaining(deadline)))


class SQLiteReader:
    """Adapt an already protected host snapshot to the common reader contract."""

    def __init__(self, db, plan):
        self.db, self.plan = db, plan

    def probe(self, deadline):
        plan = self.plan
        for sql in [plan.manifest, *(r.query for r in plan.checks), plan.statement]:
            remaining(deadline)
            self.db.execute("EXPLAIN " + sql, {plan.day: None, plan.scope: None}).close()

    def read(self, sql, params, deadline):
        return read(self.db, sql, params, deadline)
