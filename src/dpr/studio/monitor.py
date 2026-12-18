"""Local administrator views over the existing, redacted execution log."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import re
import sqlite3

from dpr.contracts import ERRORS, check


PAGE_SIZE = 10
TRACE_ID = re.compile("[0-9a-f]{32}")
# Only fixed SQL fragments are used below. Filters always bind values.
QUALITY_SQL = "t.status IN ('NOT_READY','CHECK_FAILED','OUTPUT_INVALID')"
JOIN = " FROM traces t LEFT JOIN monitor_ack a ON a.trace_id=t.trace_id "


class Monitor:
    def __init__(self, events):
        self.path = events.path
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                CREATE INDEX IF NOT EXISTS trace_time ON traces(observed_at);
                CREATE INDEX IF NOT EXISTS trace_product_time ON traces(product, observed_at);
                CREATE TABLE IF NOT EXISTS monitor_ack(
                    trace_id TEXT PRIMARY KEY REFERENCES traces(trace_id),
                    acknowledged_at TEXT NOT NULL);
            """)

            if "acknowledged_by" not in {r[1] for r in db.execute("PRAGMA table_info(monitor_ack)")}:
                db.execute("ALTER TABLE monitor_ack ADD COLUMN acknowledged_by TEXT")

    def acknowledge(self, trace_id, *, actor="admin"):
        check(type(trace_id) is str and TRACE_ID.fullmatch(trace_id), "追踪", "标识无效")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO monitor_ack(trace_id,acknowledged_at,acknowledged_by) "
                       "SELECT trace_id, ?, ? FROM traces t "
                       "WHERE trace_id=? AND " + QUALITY_SQL + " ON CONFLICT(trace_id) DO NOTHING",
                       (datetime.now(timezone.utc).isoformat(), actor, trace_id))
            row = db.execute("SELECT acknowledged_at FROM monitor_ack WHERE trace_id=?", (trace_id,)).fetchone()
            check(row, "追踪", "仅可确认已记录的质量异常")
            return dict(trace_id=trace_id, acknowledged_at=row[0])

    def report(self, hours=24, product="", version="", *, status="", stage="", rule=None,
               pending=False, trace_id="", page=1, until=None):
        check(type(hours) is int and hours in (1, 24, 168), "时间范围")
        check(type(page) is int and 1 <= page <= 1000000 and type(pending) is bool, "分页")
        check(all(type(s) is str for s in (product, version, status, stage, trace_id))
              and (rule is None or type(rule) is str), "筛选")
        check(not version or product, "版本", "请先指定产品")
        check(status in ("", "OK") or status in ERRORS, "状态")
        check(not trace_id or TRACE_ID.fullmatch(trace_id), "追踪", "请填写完整追踪 ID")
        now = datetime.now(timezone.utc)
        end = now if until is None else datetime.fromisoformat(until)
        check(end.tzinfo == timezone.utc and end <= now, "截止时间")
        start = end - timedelta(hours=hours)
        where = " WHERE t.observed_at BETWEEN ? AND ?"
        args = [start.isoformat(), end.isoformat()]
        if product:
            where += " AND t.product=?"
            args.append(product)
        if version:
            where += " AND t.version=?"
            args.append(version)

        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")  # A single WAL snapshot for totals, groups and the page.
            summary = self._summary(db, where, args, start, hours)
            for column, value in (("status", status), ("stage", stage), ("trace_id", trace_id)):
                if value:
                    where += f" AND t.{column}=?"
                    args.append(value)
            if rule is not None:
                where += " AND coalesce(t.rule,'')=?"
                args.append(rule)
            if pending:
                where += " AND " + QUALITY_SQL + " AND a.acknowledged_at IS NULL"
            matched = db.execute("SELECT count(*)" + JOIN + where, args).fetchone()[0]
            rows = db.execute("SELECT t.trace_id,t.product,t.version,t.stage,t.status,t.rule,"
                              "t.duration_ms,t.observed_at,a.acknowledged_at,a.acknowledged_by," + QUALITY_SQL +
                              " AS quality" + JOIN + where +
                              " ORDER BY t.observed_at DESC,t.trace_id DESC LIMIT ? OFFSET ?",
                              [*args, PAGE_SIZE, (page - 1) * PAGE_SIZE])
            return dict(**summary, until=end.isoformat(), since=start.isoformat(), matched=matched,
                        page=page, page_size=PAGE_SIZE,
                        records=[dict(row, quality=bool(row["quality"])) for row in rows])

    @staticmethod
    def _summary(db, where, args, start, hours):
        source = " FROM traces t" + where
        counts = dict(db.execute("SELECT status,count(*)" + source + " GROUP BY status", args))
        total = sum(counts.values())
        average = p95 = success = None
        if total:
            average = db.execute("SELECT round(avg(duration_ms),3)" + source, args).fetchone()[0]
            # Nearest rank, expressed as a zero-based offset.
            p95 = db.execute("SELECT duration_ms" + source + " ORDER BY duration_ms LIMIT 1 OFFSET ?",
                             [*args, (95 * total - 1) // 100]).fetchone()[0]
            success = round(100 * counts.get("OK", 0) / total, 2)

        buckets = 7 if hours == 168 else 12
        trend = [dict(total=0, quality=0) for _ in range(buckets)]
        # SQLite date functions lose sub-millisecond precision. Use the same UTC
        # string ordering as the window, with each internal boundary exclusive.
        width = timedelta(hours=hours) / buckets
        edges = [(start + i * width).isoformat() for i in range(1, buckets)]
        cases = " ".join(f"WHEN observed_at < ? THEN {i}" for i in range(len(edges)))
        bucket = f"CASE {cases} ELSE {buckets - 1} END"
        for index, n, quality in db.execute(
                f"SELECT {bucket},count(*),sum({QUALITY_SQL})" + source + " GROUP BY 1", [*edges, *args]):
            trend[index] = dict(total=n, quality=quality)
        issues = JOIN + where + " AND " + QUALITY_SQL
        pending = db.execute("SELECT count(*)" + issues + " AND a.acknowledged_at IS NULL", args).fetchone()[0]
        groups = db.execute(
            "SELECT product,version,status,stage,rule,count(*) AS total,"
            "sum(a.acknowledged_at IS NULL) AS pending,max(observed_at) AS latest" + issues +
            " GROUP BY product,version,status,stage,rule ORDER BY pending DESC,total DESC,latest DESC LIMIT 5", args)
        return dict(total=total, success_pct=success, average_ms=average, p95_ms=p95, counts=counts,
                    trend=trend, quality=sum(b["quality"] for b in trend), pending=pending,
                    issues=[dict(row) for row in groups])
