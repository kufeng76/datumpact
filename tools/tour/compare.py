"""Contrast the bundled project COUNT with verified results in isolated memory."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from dpr.demo import bundled, demo


def main():
    name = "project.overdue_count"
    plan, fixture = bundled(name)
    print("Demo  /  2026-12-16  /  raw SQL is for comparison only")
    print("Dept   Expected  Received  Raw SQL   Status          Verified")
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(fixture)
        db.execute("PRAGMA query_only = ON")
        for dept in ("D01", "D02", "D06", "D04", "D03"):
            params = {plan.day: "2026-12-16", plan.scope: dept}
            manifest = db.execute(plan.manifest, params).fetchone()
            expected = manifest[1] if manifest else "-"
            received = db.execute("SELECT COUNT(*) FROM project_daily "
                                  "WHERE snapshot_date = :day AND dept_id = :dept", params).fetchone()[0]
            raw = db.execute(plan.statement, params).fetchone()[0]
            result = next(demo(name, params))
            verified = result["data"][plan.column] if result["status"] == "OK" else "-"
            print(f"{dept:<7}{expected!s:<10}{received:<10}{raw:<10}{result['status']:<16}{verified}")


if __name__ == "__main__":
    main()
