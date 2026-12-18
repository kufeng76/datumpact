"""Restricted intent schema and rendering rules for COUNT proposals."""
import re

from jsonschema import Draft202012Validator

from dpr.authoring.inputs import IDENT
from dpr.contracts import check


def record(**properties):
    return dict(type="object", properties=properties, required=list(properties), additionalProperties=False)


FIELD = dict(type="string", pattern=rf"^{IDENT}$", maxLength=63)
INTENT = record(day=FIELD, scope=FIELD, unique=FIELD, metric=FIELD, filters=dict(
    type="array", maxItems=4, items=record(column=FIELD, op=dict(enum=["eq", "ne", "before_day"]),
                                         value=dict(type="string", maxLength=64))))
VALIDATOR = Draft202012Validator(INTENT)
GUIDE = """将用户需求映射为单表、按业务日和单一范围的记录数。仅输出 JSON。
day 是业务日期列，scope 是范围文本列，unique 是独立记录键。都使用提供的列名。
metric 是简短英文指标标识。filters 仅列额外的 AND 条件，不含日期和范围参数。
文本或整数等于用 eq，不等于用 ne，value 为原始值字符串。日期早于统计日用 before_day，
此时 value 为空字符串。没有额外条件用空数组。无法准确表示（例如求和、跨表）时将 metric 设为 unsupported。
禁止输出 SQL、授权、清单、样本或其他字段。"""


def offline(request, table):
    match = re.fullmatch(rf"按\s*({IDENT})\s*和\s*({IDENT})\s*统计\s*"
                         rf"(?:({IDENT})\s*为\s*([\w-]{{1,64}}?)\s*的)?记录数[。]?", request)
    check(match, "离线规则", "请按示例填写字段名，可省略「字段 为 值 的」")
    day, scope, column, value = match.groups()
    filters = [dict(column=column.lower(), op="eq", value=value)] if column else []
    return dict(day=day.lower(), scope=scope.lower(), metric=table[:56] + "_count", unique="", filters=filters)


def predicate(term, columns, day, scope):
    field, op, value = term["column"], term["op"], term["value"]
    check(field in columns and field not in (day, scope), "条件", "请检查过滤字段")
    kind = columns[field]
    if op == "before_day":
        check(kind == "DATE" and not value, "条件", "日期比较无效")
        return f"{field} < :day"
    if kind == "INTEGER":
        check(re.fullmatch(r"-?[0-9]{1,18}", value), "条件", "请使用整数")
        literal = value
    else:
        check(kind == "TEXT" and re.fullmatch(r"[\w-]{1,64}", value), "条件", "文本只允许字母、数字、汉字、下划线和短横线")
        literal = f"'{value}'"
    return f"{field} {'=' if op == 'eq' else '!='} {literal}"
