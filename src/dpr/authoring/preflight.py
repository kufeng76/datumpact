"""Diagnose wizard SQL against empty declarations, using the runtime validator."""
import sqlite3

from dpr.contracts import PackageError
from dpr.contracts.sql import FUNCTIONS, IDENT, KEYWORDS, TOKEN, validate_sql


def _hint(sql, tables, output):
    # Only expose identifiers, never echo literals, comments or entire queries.
    parts = [m for m in TOKEN.finditer(sql)
             if not m[0].isspace() and not m[0].startswith(("--", "/*"))]
    known = set(tables) | {name for fields in tables.values() for name in fields} | {output.lower()}
    for i, match in enumerate(parts):
        token = match[0]
        if not IDENT.fullmatch(token) or token.lower() in FUNCTIONS | KEYWORDS:
            continue
        line = sql.count("\n", 0, match.start()) + 1
        if i + 1 < len(parts) and parts[i+1][0] == "(":
            return (f"第 {line} 行不支持函数 {token[:63]}()。请在上游准备规范化字段，"
                    "并核对改写前后的统计口径。")
        if token.lower() not in known:
            return f"第 {line} 行无法识别 {token[:63]}。请核对 DDL 列名和过滤条件。"
    return "请核对字段拼写、保留字、运算符和条件是否完整。"


def check_statement(sql, table, columns, output, day, scope, batch):
    tables = {table: columns, batch: {day[0]: "date", scope[0]: "string",
                                     "state": "string", "expected_rows": "integer"}}
    try:
        validate_sql(sql, tables, [day[0], scope[0]], day[1], scope[1], table, batch,
                     kind="statement", column=output)
    except (ValueError, IndexError, sqlite3.Error) as exc:
        reasons = {
            "unknown or missing binding": "只允许日期和范围两个命名参数，请核对额外的占位符。",
            "top-level OR bypasses scope": "顶层 OR 会绕过范围限制。请用 AND 绑定日期和范围，将其他条件分组。",
            "expected one scoped table read": "只允许读取一张表。请在上游处理关联或子查询。",
        }
        raise PackageError("SQL 预检未通过 · " + (reasons.get(str(exc)) or _hint(sql, tables, output))) from exc
