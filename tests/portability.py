"""Independent synthetic product variant. Only used by tests, never by the engine."""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import date
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5

from tools.check import ROOT, reference, require, standards_check


def generate(folder: Path) -> None:
    # Retain the host's known grant attribute, but change the actual scope key.
    replacements = [
        ("traffic.station_daily_volume", "inventory.daily_receipts"),
        ("traffic.station_pass_snapshot", "inventory.receipt_snapshot"),
        ("traffic_readonly", "inventory_readonly"),
        ("domain: traffic", "domain: inventory"),
        ("passSnapshot", "receiptSnapshot"), ("stationVolume", "receiptCount"),
        ("station_reader", "inventory_reader"), ("station_id", "site_code"),
        ("pass_date", "receipt_day"), ("vehicle_count", "receipt_count"),
        ("station_manifest", "receipt_batches"), ("vehicle_pass", "receipts"),
        ("event_id", "receipt_id"), ("PUBLISHED", "CLOSED"),
        ("distinctEvents", "distinctReceipts"), ("reconcileEvents", "compareReceipts"),
        ("oneMetric", "singleReceiptMetric"),
        ("交通运营", "库存管理"), ("收费站", "仓库"), ("通行量", "收货量"),
        ("站点", "仓库"), ("单站", "单仓"), ("某站", "某仓"), ("每站", "每仓"),
        ("同一车多次经过按多车次计数，不能解读成去重车辆数。", "按收货单计数。"),
        ("通行车次", "收货单数"), ("车次", "收货单数"), ("通行", "收货"),
    ]
    original = ROOT / "examples/station-volume"
    for rel in ("product.odps.yaml", "runtime.yaml", "query.sql",
                "contracts/source.odcs.yaml", "contracts/result.odcs.yaml"):
        content = (original / rel).read_text(encoding="utf-8")
        for old, new in replacements:
            content = content.replace(old, new)
        content = re.sub(
            r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",
            lambda m: str(uuid5(NAMESPACE_URL, "inventory:" + m[0])), content,
        )
        target = folder / rel
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(content, encoding="utf-8")


def exercise_variant(build) -> None:
    with TemporaryDirectory() as work:
        folder = Path(work) / "inventory"
        generate(folder)
        standards_check(folder)
        evaluate = build(folder)
        for rows, expected, status in [(1, 1, "OK"), (5, 5, "OK"), (2, 3, "CHECK_FAILED")]:
            with closing(sqlite3.connect(":memory:")) as db:
                db.executescript("""
                    CREATE TABLE receipts(receipt_day DATE, site_code TEXT, receipt_id TEXT);
                    CREATE TABLE receipt_batches(
                        receipt_day DATE, site_code TEXT, publication TEXT, total INTEGER);
                    INSERT INTO receipts VALUES ('2026-12-10','W2','other');
                    INSERT INTO receipts VALUES ('2026-12-09','W1','old');
                """)
                db.executemany("INSERT INTO receipts VALUES ('2026-12-10','W1',?)",
                               [(f"R{i}",) for i in range(rows)])
                db.execute("INSERT INTO receipt_batches VALUES ('2026-12-10','W1','CLOSED',?)",
                           (expected,))
                db.commit()
                db.execute("PRAGMA query_only=ON")
                result = evaluate(
                    db, {"site_code": "W1", "receipt_day": "2026-12-10"},
                    {"id": "test", "roles": ["inventory_reader"], "effectiveStations": ["W1"]},
                    date(2026, 12, 11),
                )
                require(result["status"] == status, result)
                if status == "OK":
                    require(result.get("data") == {"receipt_count": rows}
                            and type(result["data"]["receipt_count"]) is int, result)
                else:
                    require("data" not in result and result.get("rule") == "compareReceipts", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", action="store_true")
    args = parser.parse_args()
    if args.runtime:
        sys.path.insert(0, str(ROOT / "src"))
        from dpr.acceptance import build
    else:
        build = reference
    exercise_variant(build)
    print("PASS inventory 3/3 ·", "src/dpr" if args.runtime else "reference only")
