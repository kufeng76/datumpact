"""Host-selected sources. A missing driver denotes the original SQLite binding."""
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3

from dpr.contracts import Plan, check
from .base import Reader, remaining
from .sqlite import SQLiteReader, snapshot


def validate_binding(plan: Plan, source: dict):
    if "driver" in source:
        from . import remote
        remote.validate_binding(plan, source)
    else:
        path = source.get("path")
        check(isinstance(path, str) and Path(path).is_absolute(), "host", "unapproved source")


def acquire(plan: Plan, source: dict, seconds: float):
    if "driver" in source:
        from . import remote
        return remote.acquire(plan, source, seconds)
    validate_binding(plan, source)
    uri = Path(source["path"]).as_uri() + "?mode=ro"
    return closing(sqlite3.connect(uri, uri=True, timeout=seconds))


@contextmanager
def open_reader(plan: Plan, acquire, deadline: float) -> Iterator[Reader]:
    """Adapt host-owned SQLite connections and preserve native reader contexts."""
    try:
        with acquire(remaining(deadline)) as resource:
            if isinstance(resource, sqlite3.Connection):
                with snapshot(resource, plan.tables, deadline):
                    yield SQLiteReader(resource, plan)
            else:
                yield resource
        remaining(deadline)
    except sqlite3.Error as exc:
        raise OSError("SQLite reader unavailable") from exc
