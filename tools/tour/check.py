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
for pattern in ("README*.md", "docs/quickstart*.md", "docs/commands*.md", "tools/tour/README.md"):
    for doc in ROOT.glob(pattern):
        for target in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
            if not target.startswith(("https://", "#")):
                assert (doc.parent / target.split("#")[0]).exists(), (doc, target)

for lang in ("en", "zh-CN"):
    suffix = "" if lang == "en" else ".zh-CN"
    readme = (ROOT / f"README{suffix}.md").read_text()
    guide = f"docs/quickstart{suffix}.md"
    assert guide in readme and (ROOT / guide).is_file(), guide
    for name in ("zero", "architecture", "workflow"):
        svg = media / f"{name}.{lang}.svg"
        ET.parse(svg)
        assert svg.name in readme + (ROOT / guide).read_text()
    captions = (media / f"tour.{lang}.srt").read_text().strip().split("\n\n")
    assert len(captions) >= 20
    for i, block in enumerate(captions, 1):
        assert block.startswith(f"{i}\n") and " --> " in block
    assert "demo.gif" in readme and "tour.mp4" in readme
    assert "kufeng76.github.io/datumpact/" in readme and "#agent" in readme
ET.parse(media / "cover.svg")
assert all(filename in (media / "index.html").read_text() for filename in ("agent.mp4", "tour.mp4"))
for file, low, high, width in (("tour.mp4", 160, 200, 1920), ("agent.mp4", 20, 180, 1920),
                               ("demo.gif", 20, 30, 960)):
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
print("PASS · six decisions, two guides, six diagrams, GIF, two MP4s and both caption tracks")
