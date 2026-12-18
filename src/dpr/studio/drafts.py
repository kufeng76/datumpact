"""Private authoring state. No deployment records, samples or review capabilities."""
from contextlib import closing
import json
import secrets
import sqlite3

from dpr.authoring.builder import validate_form
from dpr.contracts import check

CONFLICT = "草稿已被修改或删除，请重新打开或另存为副本"


class Drafts:
    def __init__(self, home):
        self.path = home / "drafts.sqlite"
        check(not self.path.is_symlink(), "草稿", "存储路径无效")
        self.path.touch(mode=0o600, exist_ok=True)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS drafts (
                id TEXT PRIMARY KEY, revision INTEGER NOT NULL, updated TEXT DEFAULT CURRENT_TIMESTAMP,
                name TEXT, version TEXT, purpose TEXT, document TEXT NOT NULL)""")
            if "owner" not in {r[1] for r in db.execute("PRAGMA table_info(drafts)")}:
                db.execute("ALTER TABLE drafts ADD COLUMN owner TEXT NOT NULL DEFAULT 'admin'")

    def connect(self):
        return closing(sqlite3.connect(self.path))

    def list(self, *, owner="admin"):
        with self.connect() as db:
            db.row_factory = sqlite3.Row
            return dict(items=[dict(row) for row in db.execute(
                "SELECT id,revision,updated,name,version,purpose FROM drafts WHERE owner=? ORDER BY updated DESC,rowid DESC", (owner,))])

    def open(self, id, *, owner="admin"):
        with self.connect() as db:
            row = db.execute("SELECT revision,document FROM drafts WHERE id=? AND owner=?", (id, owner)).fetchone()
        check(row, "草稿", CONFLICT)
        return dict(id=id, revision=row[0], spec=json.loads(row[1]))

    def save(self, spec, id=None, revision=None, *, owner="admin"):
        validate_form(spec)
        document = json.dumps(spec | dict(csv="", manifest="", confirmed=False), ensure_ascii=False)
        values = (spec["name"], spec["version"], spec["purpose"], document)
        with self.connect() as db, db:
            if id is None and revision is None:
                id = secrets.token_hex(16)
                revision = 0
                db.execute("INSERT INTO drafts(id,revision,name,version,purpose,document,owner) VALUES (?,1,?,?,?,?,?)",
                           (id, *values, owner))
            else:
                check(type(revision) is int, "草稿", CONFLICT)
                result = db.execute("""UPDATE drafts SET name=?,version=?,purpose=?,document=?,
                    revision=revision+1,updated=CURRENT_TIMESTAMP WHERE id=? AND revision=? AND owner=?""",
                                    (*values, id, revision, owner))
                check(result.rowcount, "草稿", CONFLICT)
        return dict(id=id, revision=revision + 1)

    def discard(self, id, revision, *, owner="admin"):
        with self.connect() as db, db:
            check(type(revision) is int and db.execute(
                "DELETE FROM drafts WHERE id=? AND revision=? AND owner=?", (id, revision, owner)).rowcount, "草稿", CONFLICT)
        return dict(status="OK")
