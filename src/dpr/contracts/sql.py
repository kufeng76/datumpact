"""Small reviewed SQLite profile. Reject constructs we cannot prove scoped."""
import re
import sqlite3
from contextlib import closing

IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
TOKEN = re.compile(
    r"[ \t\r\n]+|--[^\n]*|/\*.*?\*/|'(?:''|[^'])*'|:?[a-zA-Z_][a-zA-Z_0-9]*|"
    r"[0-9]+|<>|!=|<=|>=|[=<>(),*;+-]", re.S
)
FUNCTIONS = {"count", "trim", "nullif", "sum", "min", "max", "coalesce"}
KEYWORDS = {"select", "from", "where", "and", "or", "not", "in", "is", "null", "distinct", "as"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def tokens(sql, *, preserve_case=False):
    result = []
    pos = 0
    while pos < len(sql):
        match = TOKEN.match(sql, pos)
        require(match, "unsupported SQL token")
        word = match[0]
        pos = match.end()
        if not word.isspace() and not word.startswith(("--", "/*")):
            result.append(word.lower() if not preserve_case and IDENT.fullmatch(word) else word)
    if result and result[-1] == ";":
        result.pop()
    require(result and result[0].lower() == "select" and ";" not in result, "expected one SELECT")
    return result


def split_top(words, separator):
    parts = [[]]
    depth = 0
    for token in words:
        depth += (token == "(") - (token == ")")
        require(depth >= 0, "unbalanced parentheses")
        if depth == 0 and token == separator:
            parts.append([])
        else:
            parts[-1].append(token)
    require(depth == 0, "unbalanced parentheses")
    return parts


def scoped_read(words, tables, keys, day, scope, *, entire=False):
    require(words.count("select") == words.count("from") == words.count("where") == 1,
            "expected one scoped table read")
    index = words.index("from")
    table = words[index + 1]
    require(table in tables and words[index + 2] == "where", "undeclared table or missing WHERE")
    predicate = words[index + 3:]
    require(len(split_top(predicate, "or")) == 1, "top-level OR bypasses scope")
    terms = split_top(predicate, "and")
    if entire:
        require(len(terms) == 2, "manifest and reconciliation must cover the entire batch")
    for column, param in zip(keys, (day, scope)):
        require([column, "=", ":" + param] in terms, "missing required filter for " + param)
    return table, words[1:index]


def manifest_table(sql, tables):
    words = tokens(sql)
    table = words[words.index("from") + 1]
    require(table in tables, "undeclared manifest table")
    return table


def exact_filters(sql, keys, day, scope):
    """Force exact comparisons even under SQLite column affinity and collation."""
    raw = tokens(sql, preserve_case=True)
    params = dict(zip(keys, (":" + day, ":" + scope)))
    for index, word in enumerate(raw):
        binding = params.get(word.lower())
        if binding and raw[index + 1:index + 3] == ["=", binding]:
            raw[index] = f"+{word} COLLATE BINARY"
    return " ".join(raw)


def date_check(table, field, keys, day, scope):
    # All identifiers have passed IDENT. Values always come from SQLite bindings.
    # The modifier forces normalization even on older SQLite versions.
    return (f"SELECT COUNT(*) FROM {table} WHERE {keys[0]} = :{day} AND {keys[1]} = :{scope} "
            f"AND {field} IS NOT NULL AND (date({field}, '+0 days') IS NOT {field} "
            f"OR {field} < '0001-01-01')")


def validate_sql(sql, tables, keys, day, scope, fact, manifest, *, kind, column=None):
    raw = tokens(sql, preserve_case=True)
    words = [t.lower() if IDENT.fullmatch(t) else t for t in raw]
    require({t for t in words if t.startswith(":")} == {":" + day, ":" + scope},
            "unknown or missing binding")
    names = set(tables) | {c for columns in tables.values() for c in columns}
    names.update({"state", "expected_rows"})
    if column:
        names.add(column.lower())
    for index, token in enumerate(words):
        if token == "in":
            require(words[index + 1:index + 2] == ["("], "implicit table reads unsupported")
        if IDENT.fullmatch(token):
            require(token in KEYWORDS | FUNCTIONS | names, "unsupported SQL identifier")
    # Only the reconciliation form may contain subqueries. Check both independently.
    if kind == "quality" and words.count("select") > 1:
        parts = split_top(words[1:], "-")
        require(len(parts) == 2, "unsupported subquery")
        reads = []
        for part in parts:
            require(part[0] == "(" and part[-1] == ")", "expected scalar subquery")
            reads.append(scoped_read(part[1:-1], tables, keys, day, scope, entire=True))
        require(reads == [(fact, ["count", "(", "*", ")"]), (manifest, [column.lower()])],
                "expected scoped count minus independent manifest total")
        reconciliation = True
    else:
        table, projection = scoped_read(words, tables, keys, day, scope, entire=kind == "manifest")
        require(table == (manifest if kind == "manifest" else fact), "unexpected table")
        columns = split_top(raw[1:words.index("from")], ",")
        if kind == "statement":
            require(len(columns) == 1 and projection[-2:-1] == ["as"] and columns[0][-1] == column,
                    "wrong metric alias")
        elif kind == "quality":
            require(len(columns) == 1, "expected scalar query")
        elif kind == "manifest":
            require([c[-1] for c in columns] == ["state", "expected_rows"], "wrong manifest aliases")
            cols = split_top(projection, ",")
            require(len(cols) == 2, "expected state and expected_rows")
            for expr, alias in zip(cols, ("state", "expected_rows")):
                require(expr == [alias] or expr[1:] == ["as", alias], "invalid manifest alias")
                require(expr[0] in tables[manifest] and expr[0] not in keys,
                        "expected independent manifest column")
            require(tables[manifest][cols[0][0]] == "string" and
                    tables[manifest][cols[1][0]] == "integer", "invalid manifest fields")
            column = cols[1][0]
        reconciliation = False

    # Prepare only, against empty column declarations. No fixture or source access.
    ctes = [f"{table} AS (SELECT " + ", ".join(f"NULL AS {c}" for c in cols) + ")"
            for table, cols in tables.items()]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("EXPLAIN WITH " + ", ".join(ctes) + " " + sql, {day: None, scope: None})
    return column if kind == "manifest" else reconciliation
