"""Isolated trial adapter. The host supplies and owns the connection."""
from contextlib import nullcontext
from datetime import date
from pathlib import Path
import sqlite3

from .executor import execute
from .loader import compile_draft


def build(folder: Path):
    plan = compile_draft(folder)

    def run(db: sqlite3.Connection, params: dict, principal: dict | None, today: date) -> dict:
        return execute(plan, lambda _: nullcontext(db), params, principal, today)

    return run
