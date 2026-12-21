"""Public entry points and local preview assets."""
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Discovery(unittest.TestCase):
    def test_social_preview(self):
        base = ROOT / 'docs/media/social'
        self.assertEqual(struct.unpack('>II', base.with_suffix('.png').read_bytes()[16:24]), (1280, 640))
        svg = base.with_suffix('.svg').read_text()
        for label in ('One SQL metric.', 'REST and MCP.', 'OK → 0', 'NOT_READY → Pending'):
            self.assertIn(label, svg)

    def test_bilingual_path(self):
        # Keep this pinned until the next public wheel has passed anonymous installation.
        version = "0.2.0a2"
        release = "https://github.com/kufeng76/datumpact/releases"
        wheel = f"{release}/download/v{version}/datumpact_runtime-{version}-py3-none-any.whl"
        for suffix, lang in [('', 'en'), ('.zh-CN', 'zh')]:
            home = (ROOT / f'README{suffix}.md').read_text()
            self.assertLess(home.index('3 → 2 → 3'), home.index('D03'))
            self.assertIn('overdue_count', home)
            for page in (home, (ROOT / f'docs/quickstart{suffix}.md').read_text()):
                self.assertIn(f'playground.html?lang={lang}', page)
                self.assertIn(f'quickstart{suffix}.md#clients' if page == home else 'id="clients"', page)
                self.assertIn(f"{release}/tag/v{version}", page)
                commands = [line for line in page.splitlines() if line.startswith("uvx --from https:")]
                self.assertEqual(commands, [
                    f"uvx --from {wheel} datumpact-runtime demo",
                    f"uvx --from {wheel} datumpact-runtime console",
                ])

    def test_offline_fallback_and_english_steps(self):
        for suffix in ("", ".zh-CN"):
            intro = (ROOT / f"README{suffix}.md").read_text().split("\n## ", 1)[0]
            self.assertIn("docs/media/playground.html", intro)
            self.assertIn("github.io/datumpact/?lang=", intro)
        tour = (ROOT / "docs/studio-tour.md").read_text()
        quick = (ROOT / "docs/quickstart.md").read_text()
        for control in ("Repair SQL", "Apply suggestion", "Review candidate", "Copy check command"):
            self.assertIn(control, tour)
        for control in ("Run query", "Review release", "Copy check command"):
            self.assertIn(control, quick)

    def test_orders_walkthrough_uses_english_control_labels(self):
        import json
        source = (ROOT / "src/dpr/web/i18n.js").read_text(encoding="utf-8")
        english, _ = json.JSONDecoder().raw_decode(source.split("const english = ", 1)[1])
        guide = (ROOT / "docs/sql-migration.md").read_text(encoding="utf-8")
        walkthrough = guide.split("**Choose a route.**", 1)[1].split("**Try a failure.**", 1)[0]

        for controls in (
            ("新建数据产品", "订单统计示例"),
            ("新建数据产品", "从已有 SQL 开始"),
            ("解析 SQL",),
            ("确认字段映射",),
            ("验证并试跑",),
            ("审核发布",),
            ("已审核当前版本",),
            ("确认发布",),
            ("接入示例",),
        ):
            with self.subTest(controls=controls):
                label = " → ".join(english[control] for control in controls)
                self.assertIn(f"**{label}**", walkthrough)


class Studio(unittest.TestCase):
    def test_translation_inventory(self):
        import json
        import re
        web = ROOT / 'src/dpr/web'
        source = (web / 'i18n.js').read_text()
        table, _ = json.JSONDecoder().raw_decode(source.split('const english = ', 1)[1])
        for path in [web / 'index.html', *web.glob('*.js')]:
            if path.name == 'i18n.js':
                continue
            for phrase in re.split(r"""[\n"'<>$`{}]+""", path.read_text()):
                if re.search('[一-龥]', phrase):
                    self.assertTrue(table.get(phrase.strip()), (path.name, phrase))

    def test_studio_diagnostics_have_english_copy(self):
        import ast
        import json
        import re
        source = (ROOT / 'src/dpr/web/i18n.js').read_text()
        table, _ = json.JSONDecoder().raw_decode(source.split('const english = ', 1)[1])
        missing = set()
        for folder in ('studio', 'authoring', 'assistant'):
            for path in (ROOT / 'src/dpr' / folder).glob('*.py'):
                for call in ast.walk(ast.parse(path.read_text())):
                    if not isinstance(call, ast.Call) or getattr(call.func, 'id', '') not in ('check', 'PackageError'):
                        continue
                    for arg in call.args:
                        if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                                and re.search('[一-龥]', arg.value) and not table.get(arg.value)):
                            missing.add(arg.value)
        self.assertFalse(missing, sorted(missing))

    def test_unsupported_shapes_have_specific_next_steps(self):
        from dpr.authoring.inputs import inspect_sql
        from dpr.contracts import PackageError
        base = ROOT / 'examples/wizard/orders'
        sql = (base / 'v1.sql').read_text()
        ddl = (base / 'schema.sql').read_text()
        for token, query in [('JOIN', sql.replace('WHERE', 'JOIN other ON 1=1 WHERE')),
                             ('GROUP BY', sql + ' GROUP BY store_id'),
                             ('SUM', sql.replace('COUNT(*)', 'SUM(refunded)'))]:
            with self.assertRaisesRegex(PackageError, token):
                inspect_sql(query, ddl)
        inspect_sql(sql + " AND status != 'JOIN SUM GROUP BY'", ddl)


class Package(unittest.TestCase):
    def test_description_links_survive_outside_github(self):
        import re
        import tomllib
        package = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
        desc = (ROOT / package["readme"]).read_text()
        links = re.findall(r'\]\(([^)]+)\)', desc)
        self.assertTrue(links)
        self.assertTrue(all(link.startswith("https://") for link in links))

    def test_sdist_limits_top_level_inputs(self):
        import tomllib
        cfg = tomllib.loads((ROOT / "pyproject.toml").read_text())
        sources = set(cfg["tool"]["hatch"]["build"]["targets"]["sdist"]["only-include"])
        self.assertTrue({"docs", "src", "tools", "tests", "examples", "schemas", "uv.lock"} <= sources)
        self.assertFalse({"notes", "var", ".", "*", ".env"} & sources)

    def test_sdist_rejects_unreviewed_content(self):
        import io
        import tarfile
        import tempfile
        from tools.check_distribution import verify_source
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "example.tar.gz"
            with tarfile.open(archive, "w:gz") as tgz:
                for file in ("README.md", "notes/trial.md", "PKG-INFO"):
                    tgz.addfile(tarfile.TarInfo("example/" + file), io.BytesIO())
            with self.assertRaises(AssertionError):
                verify_source(archive, {"README.md"})
            verify_source(archive, {"README.md", "notes/trial.md"})
