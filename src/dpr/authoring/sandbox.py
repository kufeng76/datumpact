"""Local wizard starters and explicit, non-authorizing synthetic CSV edits."""
import csv
from io import StringIO

from .builder import PROFILES, sample
from .inputs import check_text, inspect_sql
from dpr.demo import EXAMPLES, EXAMPLES_BY_NAME
from dpr.contracts import PackageError, check


def starter(profile):
    if profile == "orders":
        folder = EXAMPLES / "wizard" / "orders"
        return dict(profile="station", name="orders.valid_count", version="1.0.0",
                    purpose="已支付订单数（含退款）", unique="order_id", confirmed=False,
                    sql=(folder / "v1.sql").read_text(), ddl=(folder / "schema.sql").read_text(),
                    csv=(folder / "rows.csv").read_text(), manifest=(folder / "manifest.csv").read_text(),
                    day="2026-12-16", scope="S001", ready="PUBLISHED")
    if profile == "custom":
        return dict(profile="station", name="", version="1.0.0", purpose="", sql="", ddl="",
                    csv="", manifest="", unique="", ready="READY", day="2026-12-16",
                    scope="S001", confirmed=False)
    return sample(profile) | {"confirmed": False}


def remap(*, sql, ddl, rows, manifest, original, target, profile):
    check(profile in PROFILES and isinstance(original, str) and 0 < len(original) <= 512
          and original != target, "范围", "请填写与目标不同的原始样本编码")
    principal = EXAMPLES_BY_NAME[PROFILES[profile]].principal
    grants = next(v for k, v in principal.items() if k.startswith("effective"))
    check(target in grants, "范围", "目标不在当前沙箱范围内")
    _, cols, _, day, scope = inspect_sql(sql, ddl)
    found = False

    def convert(text, header):
        nonlocal found
        check(isinstance(text, str) and len(text) <= 512000, "CSV", "样本过长")
        source = csv.reader(StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
        check(next(source, None) == header, "CSV", "请按字段映射填写表头")
        idx = header.index(scope[0])
        result = StringIO(newline="")
        writer = csv.writer(result, lineterminator="\n")
        writer.writerow(header)
        for n, row in enumerate(source):
            check(n < 5000 and len(row) == len(header), "CSV", "请核对列数和行数")
            check(row[idx] != target, "范围", "目标编码已存在，请选择未使用的编码，避免合并两个范围")
            if row[idx] == original:
                row[idx] = target
                found = True
            writer.writerow(row)
        return result.getvalue()

    try:
        facts = convert(rows, list(cols))
        batches = convert(manifest, [day[0], scope[0], "state", "expected_rows"]) if manifest.strip() else ""
    except csv.Error as exc:
        raise PackageError("请检查 CSV 引号和列数") from exc
    check(found, "范围", "两份 CSV 的范围列均未找到这个编码")
    return dict(csv=facts, manifest=batches, scope=target)


def states(sql, ddl, manifest):
    """Read-only wizard hints. The normal trial still validates all evidence."""
    check_text(manifest, "清单", 512000)
    _, _, _, day, scope = inspect_sql(sql, ddl)
    reader = csv.reader(StringIO(manifest.lstrip("\ufeff"), newline=""), strict=True)
    rows = []
    try:
        if next(reader, None) != [day[0], scope[0], "state", "expected_rows"]:
            return dict(rows=[])
        for row in reader:
            if len(row) != 4 or len(rows) >= 5000:
                return dict(rows=[])
            rows.append([reader.line_num, *row[:3]])
    except csv.Error:
        return dict(rows=[])
    return dict(rows=rows)
