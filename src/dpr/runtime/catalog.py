"""SQLite artifact registry. Use a new connection for each short transaction."""
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3

from dpr.contracts import check
from dpr.contracts.artifacts import capture, digest, verify

SCHEMA = """
CREATE TABLE IF NOT EXISTS products(name TEXT PRIMARY KEY, id TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS packages(
 name TEXT REFERENCES products, version TEXT, status TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL,
 artifact BLOB NOT NULL, PRIMARY KEY(name, version));
CREATE TABLE IF NOT EXISTS reviews(
 sha256 TEXT PRIMARY KEY REFERENCES packages(sha256), binding TEXT NOT NULL,
 approved INTEGER NOT NULL DEFAULT 0, trial_at TEXT DEFAULT CURRENT_TIMESTAMP, approved_at TEXT);
CREATE TABLE IF NOT EXISTS live(
 name TEXT PRIMARY KEY, sha256 TEXT REFERENCES packages(sha256), binding TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS changes(
 seq INTEGER PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT, action TEXT NOT NULL,
 happened TEXT DEFAULT CURRENT_TIMESTAMP);
"""


class Catalog:
    def __init__(self, home):
        self.home = Path(home)
        self._transaction = None
        self.home.mkdir(parents=True, mode=0o700, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)

    @contextmanager
    def atomic(self):
        """Group operations on a private, request-scoped catalog into one transaction."""
        with self.connect(write=True) as db:
            self._transaction = db
            try:
                yield
            finally:
                self._transaction = None

    @contextmanager
    def connect(self, write=False):
        if self._transaction is not None:
            yield self._transaction
            return
        with closing(sqlite3.connect(self.home / "catalog.sqlite")) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db

    def list(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("""
                SELECT p.name,version,status,p.sha256,l.sha256 IS NOT NULL AS deployed
                FROM packages p LEFT JOIN live l ON p.sha256=l.sha256 ORDER BY p.name,version""")]

    def install(self, path):
        blob = capture(path)
        sha = digest(blob)
        plan = verify(blob, sha)
        with self.connect(write=True) as db:
            db.execute("INSERT OR IGNORE INTO products VALUES (?,?)", (plan.name, plan.product_id))
            check(db.execute("SELECT 1 FROM products WHERE name=? AND id=?",
                             (plan.name, plan.product_id)).fetchone(), "product", "identity conflict")
            db.execute("INSERT OR IGNORE INTO packages VALUES (?,?,?,?,?)",
                       (plan.name, plan.version, plan.status, sha, blob))
            check(db.execute("SELECT 1 FROM packages WHERE name=? AND version=? AND sha256=?",
                             (plan.name, plan.version, sha)).fetchone(), "version", "content conflict")
        return next(row for row in self.list() if row["sha256"] == sha)

    def active(self):
        with self.connect() as db:
            return [verify(r["artifact"], r["sha256"]) for r in db.execute(
                "SELECT * FROM packages JOIN live USING(name,sha256) ORDER BY name")]
