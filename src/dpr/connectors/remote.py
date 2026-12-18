"""Optional, loopback-only relational readers. No endpoint or credentials in DPS."""
from contextlib import contextmanager
import os
from time import monotonic

from dpr.contracts import PackageError, check
from .base import remaining
from .doris import Doris
from .mysql import MySQL


def validate_binding(plan, source):
    check(set(source) == {"driver", "database", "port", "user", "tables", "role", "grants", "product"}
          and source["driver"] in ("mysql", "doris") and source["database"] == "dpr_lab"
          and source["user"] == "dpr_reader" and type(source["port"]) is int and 0 < source["port"] < 65536,
          "lab", "unsupported local source")


@contextmanager
def acquire(plan, source, seconds):
    deadline = monotonic() + seconds
    validate_binding(plan, source)
    secret = os.environ.get("DPR_LAB_PASSWORD")
    if not secret:
        raise OSError("missing local reader credential")
    try:
        import pymysql
    except ImportError:
        raise OSError("install the optional lab dependencies") from None
    try:
        with pymysql.connect(host="127.0.0.1", port=source["port"], user=source["user"], password=secret,
                             database=source["database"], connect_timeout=remaining(deadline),
                             read_timeout=remaining(deadline), write_timeout=remaining(deadline),
                             autocommit=True, local_infile=False) as db:
            if source["driver"] == "doris":
                session = Doris(db, plan)
            else:
                session = MySQL(db, plan)
            session.begin(deadline)
            yield session
            if source["driver"] == "mysql":
                session.command("ROLLBACK", (), deadline)
    except pymysql.Error as exc:
        if exc.args[:1] in ((3024,), (1205,), (1317,)) or monotonic() >= deadline:
            raise TimeoutError from None
        raise OSError("local reader unavailable") from None
    except PackageError:
        raise OSError("local reader failed capability check") from None
