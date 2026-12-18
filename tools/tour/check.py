"""Check the public tour files and the decisions shown in the guide."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
media = ROOT / "docs/media"
for pattern in ("CONTRIBUTING.md", "docs/first-contributions.md", "docs/issues.md", "README*.md", "docs/quickstart*.md", "docs/commands*.md",
                "docs/studio-tour*.md", "docs/sql-migration*.md", "docs/version-reuse*.md", "tools/tour/README.md"):
    for doc in ROOT.glob(pattern):
        for target in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
            if not target.startswith(("https://", "#")):
                assert (doc.parent / target.split("#")[0]).exists(), (doc, target)

for path in ("CONTRIBUTING.md", "docs/issues.md"):
    assert "first-contributions.md" in (ROOT / path).read_text(), path
assert (ROOT / ".github/ISSUE_TEMPLATE/first_run.md").exists()

for lang in ("en", "zh-CN"):
    suffix = "" if lang == "en" else ".zh-CN"
    readme = (ROOT / f"README{suffix}.md").read_text()
    guide = f"docs/quickstart{suffix}.md"
    assert guide in readme and (ROOT / guide).is_file(), guide
    guides = [f"docs/{name}{suffix}.md" for name in ("sql-migration", "version-reuse", "studio-tour")]
    assert all(g in readme for g in guides)
    assert "studio-tour" in readme.split("\n## ", 1)[0], "Show the Studio guide before the first section"
    studio = (ROOT / guides[-1]).read_text()
    examples = ROOT / "examples/wizard/receipts"
    for fixture in ("schema.sql", "all.sql", "rows.csv", "manifest.csv"):
        assert (examples / fixture).read_text().strip() in studio, (lang, fixture)
    for shot in ("start", "unchecked", "repair", "diff"):
        assert f"media/studio-{shot}.png" in studio
    content = readme + (ROOT / guide).read_text() + "".join((ROOT / g).read_text() for g in guides)
    for name in ("zero", "architecture", "workflow", "order-sql", "order-versions", "reuse"):
        svg = media / f"{name}.{lang}.svg"
        ET.parse(svg)
        assert svg.name in content
    for clip, minimum in (("tour", 20), ("migration", 13), ("versions", 11), ("studio", 12)):
        captions = (media / f"{clip}.{lang}.srt").read_text().strip().split("\n\n")
        assert len(captions) >= minimum
        for i, block in enumerate(captions, 1):
            assert block.startswith(f"{i}\n") and " --> " in block
    for target in ("studio.mp4", "#studio", "versions.gif", "#versions", "#migration", "assess.html", "tools/tour/lifecycle.py"):
        assert target in readme, target
    assert "demo.gif" in readme and "tour.mp4" in readme
    assert "kufeng76.github.io/datumpact/" in readme and "#agent" in readme
ET.parse(media / "cover.svg")
assert all(filename in (media / "index.html").read_text() for filename in ("studio.mp4", "agent.mp4", "tour.mp4", "migration.mp4", "versions.mp4", "assess.html"))
for file, low, high, width in (("studio.mp4", 85, 102, 1920), ("tour.mp4", 160, 200, 1920), ("agent.mp4", 20, 180, 1920),
                               ("migration.mp4", 115, 145, 1920), ("versions.mp4", 90, 120, 1920),
                               ("versions.gif", 18, 25, 900), ("demo.gif", 20, 30, 960)):
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", media / file]))
    assert low <= float(info["format"]["duration"]) <= high
    assert info["streams"][0]["width"] == width
    if file.endswith("mp4"):
        assert info["streams"][0]["height"] == 1080
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", media / file, "-f", "null", "-"], check=True)
out = subprocess.check_output([sys.executable, "-m", "dpr", "demo"], cwd=ROOT,
                              env=dict(os.environ, PYTHONPATH="src"), text=True)
rows = [json.loads(line) for line in out.splitlines()]
assert [(r["scenario"], r["status"], r.get("data")) for r in rows] == [
    ("D01", "OK", {"overdue_count": 2}), ("D06", "OK", {"overdue_count": 0}),
    ("D04", "NOT_READY", None), ("D03", "CHECK_FAILED", None),
    ("S001", "OK", {"vehicle_count": 3}), ("S009", "FORBIDDEN", None)]
assert rows[3]["rule"] == "reconcile"
assert all(("data" in r) == (r["status"] == "OK") for r in rows)
print("PASS · six decisions, eight guides, twelve diagrams, two GIFs, five MP4s and eight caption tracks")
