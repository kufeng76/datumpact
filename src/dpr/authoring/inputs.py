"""Bounded parsing of user-supplied DDL, COUNT statements and CSV evidence."""
import csv
from datetime import date
from io import StringIO
import re

from dpr.contracts import PackageError, check
from dpr.contracts.sql import TOKEN, split_top, tokens
from .preflight import check_statement

IDENT = r"[A-Za-z_][A-Za-z_0-9]{0,62}"
BATCH = "dpr_manifest"
TYPES = {"DATE": "date", "TEXT": "string", "INTEGER": "integer"}


def check_text(value, field, limit):
    check(type(value) is str and len(value) <= limit and "\x00" not in value,
          field, "输入过长或包含空字符")
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise PackageError(f"{field}: 需要 UTF-8 文本") from exc


def schema(ddl):
    check_text(ddl, "DDL", 8192)
    # Parse declarations as data. Never send a submitted DDL string to SQLite.
    match = re.fullmatch(rf"\s*CREATE\s+TABLE\s+({IDENT})\s*\(([^()]+)\)\s*;?\s*",
                         ddl, re.I | re.ASCII)
    check(match, "DDL", "仅支持单条 CREATE TABLE，列类型为 DATE、TEXT 或 INTEGER")
    table = match[1].lower()
    check(table != BATCH and not table.startswith("sqlite_"), "DDL", "表名保留")
    columns = {}
    for part in match[2].split(","):
        col = re.fullmatch(rf"\s*({IDENT})\s+(DATE|TEXT|INTEGER)(\s+NOT\s+NULL)?\s*",
                           part, re.I | re.ASCII)
        check(col and len(columns) < 32 and col[1].lower() not in columns, "DDL", "字段无效、重复或超过 32 列")
        columns[col[1].lower()] = (col[2].upper(), bool(col[3]))
    return table, columns


def inspect_sql(sql, ddl):
    check_text(sql, "SQL", 8192)
    table, cols = schema(ddl)
    try:
        words = tokens(sql, preserve_case=True)
        lower = [w.lower() for w in words]
        check("join" not in lower, "SQL", "暂不支持 JOIN，请上游先交付一张已核对关联关系的表。")
        check(not any(pair == ("group", "by") for pair in zip(lower, lower[1:])),
              "SQL", "暂不支持 GROUP BY，当前每次只返回指定日期与范围的一个计数。")
        check(lower[:3] != ["select", "sum", "("], "SQL", "暂不支持 SUM，求和不能替换为 COUNT(*)。请保留原口径。")
        check(lower[:6] == ["select", "count", "(", "*", ")", "as"] and
              lower[7:10] == ["from", table, "where"] and re.fullmatch(IDENT, words[6]),
              "SQL", "仅支持 SQLite 的 SELECT COUNT(*) AS 指标 FROM 单表 WHERE 条件")
        check("group" not in lower and lower.count("select") == 1,
              "SQL", "暂不支持 JOIN、分组或子查询，请先评估上游预处理")
        keys = {}
        for term in split_top([w if w.startswith(":") else w.lower() for w in words[10:]], "and"):
            if len(term) == 3 and term[1] == "=" and term[2].startswith(":"):
                key = term[0].lower()
                kind = cols[key][0]
                check(kind in ("DATE", "TEXT") and kind not in keys, "SQL", "范围或日期映射不唯一")
                keys[kind] = (key, term[2][1:])
        day, scope = keys["DATE"], keys["TEXT"]
        check(day[1] != scope[1] and not {day[0], scope[0]} & {"state", "expected_rows"},
              "SQL", "日期和范围须独立绑定，清单字段不可重名")
        check_statement(sql, table, {c: TYPES[t] for c, (t, _) in cols.items()},
                        words[6], day, scope, BATCH)
        return table, cols, words[6], day, scope
    except PackageError:
        raise
    except ValueError as exc:
        raise PackageError("SQL: 请使用单条 SELECT、配对括号和支持的字符。") from exc
    except (IndexError, KeyError) as exc:
        raise PackageError("SQL: 仅支持 SQLite 命名参数，须分别绑定 DATE 业务日和 TEXT 范围") from exc


def parse_csv(text, columns, label):
    try:
        reader = csv.reader(StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
        check(next(reader, None) == list(columns), label, "表头须与字段顺序一致")
        rows = []
        for values in reader:
            check(len(values) == len(columns) and len(rows) < 5000, label, "列数不符或超过 5000 行")
            row = []
            for (field, (kind, required)), value in zip(columns.items(), values):
                check(len(value) <= 512 and (value or not required) and "\0" not in value,
                      label, f"第 {reader.line_num} 行 {field} 无效")
                if value and kind == "DATE":
                    check(date.fromisoformat(value).isoformat() == value, label, "日期须为 YYYY-MM-DD")
                if value and kind == "INTEGER":
                    check(re.fullmatch(r"-?[0-9]{1,18}", value), label, "需要整数")
                    row.append(int(value))
                else:
                    row.append(value or None)
            rows.append(row)
        return rows
    except PackageError:
        raise
    except (ValueError, csv.Error) as exc:
        raise PackageError(f"{label}: 日期或 CSV 格式错误") from exc


def adapt_query(original, candidate, ddl):
    """Keep the caller's names when repairing predicates on the same scope."""
    _, _, output, day, scope = inspect_sql(original, ddl)
    _, _, _, new_day, new_scope = inspect_sql(candidate, ddl)
    check((day[0], scope[0]) == (new_day[0], new_scope[0]), "辅助修正",
          "日期列或范围列已变化。请重新描述条件，或在新产品中单独验证。")
    bindings = {":" + new_day[1]: ":" + day[1], ":" + new_scope[1]: ":" + scope[1]}
    # Rewrite the alias following AS and complete parameter tokens in one pass.
    # Comments, string literals and overlapping or swapped names stay unambiguous.
    parts = []
    alias = False
    for token in TOKEN.finditer(candidate):
        word = token[0]
        if word.isspace() or word.startswith(("--", "/*")):
            parts.append(word)
            continue
        parts.append(output if alias else bindings.get(word, word))
        alias = word.lower() == "as"
    sql = "".join(parts)
    check(inspect_sql(sql, ddl)[2:] == (output, day, scope), "辅助修正", "无法保留原调用约定")
    return dict(sql=sql, output=output, parameters=[day[1], scope[1]])
