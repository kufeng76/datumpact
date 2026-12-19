"""Regenerate the synthetic playback or export only the public Pages files."""
import argparse
import asyncio
from contextlib import closing, nullcontext
import json
from pathlib import Path
import shutil
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from dpr.demo import bundled
from dpr.studio.workspace import simulated
from tools.demo_m2 import PROJECT, parameters, post
from tools.tour.lifecycle import console, Demo

MEDIA = ROOT / "docs/media"
PUBLIC = {"index.html", "assess.html", "playground.html", "records.js", "agent.mp4"} | {
    clip + suffix for clip in ("tour", "migration", "versions", "studio")
    for suffix in (".mp4", ".en.srt", ".zh-CN.srt")
}


def export(folder):
    if folder.exists():
        raise FileExistsError(folder)
    for name in PUBLIC:
        source = MEDIA / name
        if source.is_symlink() or not source.is_file():
            raise ValueError(name)
    # Never copy an edited JS payload, even if someone skipped the unit tests.
    recording = serialize(asyncio.run(asyncio.wait_for(capture(), 60)))
    if (MEDIA / "records.js").read_text() != recording:
        raise ValueError("Stale or edited records.js. Regenerate and review the replay.")
    folder.mkdir()
    (folder / ".nojekyll").touch()
    (folder / "records.js").write_text(recording)
    for name in sorted(PUBLIC - {"records.js"}):
        shutil.copyfile(MEDIA / name, folder / name)


def business(row):
    if (row.get("product") != PROJECT or row.get("status") not in ("OK", "NOT_READY", "CHECK_FAILED")
            or ("data" in row) != (row["status"] == "OK")):
        raise ValueError("invalid delivery")
    if "data" in row:
        data = row["data"]
        if (type(data) is not dict or set(data) != {"overdue_count"}
                or type(data["overdue_count"]) is not int or data["overdue_count"] < 0):
            raise ValueError("invalid replay count")
    return {k: row[k] for k in ("product", "version", "status", "stage", "rule", "data") if k in row}


async def capture():
    plan, fixture = bundled(PROJECT)
    sql = (ROOT / "examples/project-overdue/query.sql").read_text().strip()
    cases = {}
    with console() as (home, url), closing(sqlite3.connect(":memory:")) as original:
        original.executescript(fixture)
        host = Demo(home, url)
        async with host.client() as client:
            for key in ("D06", "missing", "restore", "D04", "D03", "D01"):
                dept = "D06" if key in ("missing", "restore") else key
                params = parameters(PROJECT, dept)
                scenario = "missing" if key == "missing" else "normal"
                row = business(host.admin("query", name=PROJECT, parameters=params, scenario=scenario))
                # Fault injection stays in the built-in Studio sandbox only.
                if scenario == "normal":
                    rest = post(url, host.token, PROJECT, params)
                    rpc = await client.call_tool("query_product", dict(product_id=PROJECT, parameters=params))
                    if rpc.isError or not row == business(rest) == business(rpc.structuredContent):
                        raise ValueError(f"protocol mismatch for {key}")
                source = simulated(PROJECT, scenario, params) if key == "missing" else nullcontext(original)
                with source as db:
                    db.execute("PRAGMA query_only=ON")
                    manifest = db.execute(plan.manifest, params).fetchone()
                    received = db.execute("SELECT COUNT(*) FROM project_daily WHERE snapshot_date=:day "
                                          "AND dept_id=:dept", params).fetchone()[0]
                    cases[key] = dict(dept=dept, raw=db.execute(sql, params).fetchone()[0],
                                      expected=manifest[1] if manifest else None, received=received, response=row)
    return dict(sql=sql, cases=cases)


def serialize(data):
    return "const recording = " + json.dumps(data, indent=2) + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="new directory outside the checkout")
    args = parser.parse_args()
    if args.export:
        export(args.export)
    else:
        (MEDIA / "records.js").write_text(serialize(asyncio.run(asyncio.wait_for(capture(), 60))))
