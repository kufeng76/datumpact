"""Verify a built wheel in a fresh environment outside the checkout."""
import json
import os
from pathlib import Path
import selectors
import shutil
import signal
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import tomllib
from urllib.request import build_opener, ProxyHandler, Request
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
NAME = f"datumpact_runtime-{VERSION}-py3-none-any.whl"
EXPECTED = [
    ("D01", "OK", {"overdue_count": 2}), ("D06", "OK", {"overdue_count": 0}),
    ("D04", "NOT_READY", None), ("D03", "CHECK_FAILED", None),
    ("S001", "OK", {"vehicle_count": 3}), ("S009", "FORBIDDEN", None),
]


def verify_source(path, reviewed):
    """Compare an sdist with the intended release tree without extracting it."""
    with tarfile.open(path, "r:gz") as archive:
        files = []
        for entry in archive:
            assert entry.isfile() or entry.isdir(), entry.name
            if entry.isfile():
                prefix, _, name = entry.name.partition("/")
                assert prefix == path.name.removesuffix(".tar.gz"), entry.name
                files.append(name)
        expected = reviewed | {"PKG-INFO"}
        assert len(files) == len(set(files)), "duplicate source entry"
        assert set(files) == expected, sorted(set(files) ^ expected)


def verify_archive(wheel):
    with ZipFile(wheel) as archive:
        names = archive.namelist()
        metadata, = [n for n in names if n.endswith(".dist-info/METADATA")]
        assert (ROOT / "docs/runtime.md").read_text().strip() in archive.read(metadata).decode()
        for item in ("entry_points.txt", "LICENSE", "THIRD_PARTY_NOTICES.md",
                     "ODPS-LICENSE", "ODCS-LICENSE"):
            assert any(name.endswith("/" + item) for name in names), item
        assert not any(name.endswith(("cases.yaml", ".pyc", ".mp4", ".db", ".key"))
                       or name.startswith(("tools/", "var/", "tests/")) for name in names)
        for spec in ("odcs.json", "odps.json"):
            assert archive.read("dpr/schemas/" + spec) == (ROOT / "schemas" / spec).read_bytes()


def verify_console(command, cwd, env):
    client = build_opener(ProxyHandler({}))
    with subprocess.Popen([command, "console", "--no-open", "--port", "0"], cwd=cwd,
                          env=env, stdout=subprocess.PIPE, text=True) as proc:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                assert selector.select(20), "console startup timeout"
            config = json.loads(proc.stdout.readline())
            url = config["url"]
            key = Path(config["key_file"])
            assert url.startswith("http://127.0.0.1:") and key.resolve().is_relative_to(cwd)
            for asset in ("", "style.css", "app.js", "i18n.js", "studio.js", "team.js",
                          "monitor.js", "review.js", "layers.svg"):
                with client.open(url + "/" + asset, timeout=10) as response:
                    assert response.read() == (ROOT / "src/dpr/web" / (asset or "index.html")).read_bytes()
            body = dict(name="project.overdue_count", parameters=dict(day="2026-12-16", dept="D06"))
            req = Request(url + "/console/query", data=json.dumps(body).encode(), headers={
                "Origin": url, "X-DPR-Console": key.read_text().strip(), "Content-Type": "application/json"})
            with client.open(req, timeout=10) as response:
                assert json.load(response)["data"] == {"overdue_count": 0}
            catalog = Request(url + "/console/catalog", data=b"{}", headers=req.headers)
            with client.open(catalog, timeout=10) as response:
                interpreter = json.load(response).get("installed_python")
            assert interpreter == str(command.with_name("python")), "installed console needs a standalone verifier"
            subprocess.run([interpreter, "-I", "-m", "dpr.cli.verify", "--product", body["name"],
                            "--params", json.dumps(body["parameters"]), "--version", "1.0.0", "--expect", "0",
                            "--field", "overdue_count", "var/console", url.rsplit(":", 1)[1]],
                           cwd=cwd, env=env, check=True, timeout=40)
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise
        assert proc.returncode == 0 and not key.exists()


def check(wheel, cwd):
    verify_archive(wheel)
    env = os.environ.copy()
    for name in ("PYTHONPATH", "VIRTUAL_ENV", "DPR_TOKEN", "DPR_OLLAMA_MODEL", "PYTHONHOME"):
        env.pop(name, None)
    env["PYTHONNOUSERSITE"] = "1"
    options = dict(cwd=cwd, env=env, text=True)
    python = cwd / "env/bin/python"
    command = python.with_name("datumpact-runtime")
    subprocess.run(["uv", "venv", "env", "--python", sys.executable], check=True, **options)
    subprocess.run(["uv", "pip", "install", "--python", python, wheel], check=True, **options)
    for resource in ("schemas/odps.json", "examples/project-overdue/runtime.yaml"):
        fake = cwd / resource
        fake.parent.mkdir(parents=True)
        fake.write_text("invalid")
    for args in ([command], [python, "-I", "-m", "dpr"]):
        output = subprocess.check_output([*args, "demo", "--format", "json"], timeout=20, **options)
        rows = [json.loads(line) for line in output.splitlines()]
        assert [(r["scenario"], r["status"], r.get("data")) for r in rows] == EXPECTED
        assert all(("data" in r) == (r["status"] == "OK") for r in rows)
    table = subprocess.check_output([command, "demo", "--format", "table"], timeout=20, **options)
    for scenario, status, data in EXPECTED:
        row = next(line for line in table.splitlines() if line.startswith(scenario))
        assert row.split()[:3] == [scenario, status, str(next(iter(data.values()))) if data else "-"]
    verify_console(command, cwd, env)
    # Reuse the real protocol tests. Their relative src directory is absent in this sandbox.
    tests = cwd / "tests"
    tests.mkdir()
    for name in ("test_demo_clients.py", "test_console.py"):
        shutil.copyfile(ROOT / "tests" / name, tests / name)
    subprocess.run([python, "-I", "-m", "unittest", "discover", "-s", "tests"],
                   check=True, timeout=100, **options)
    print("PASS installed wheel · six decisions, console, REST and MCP")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
        verify_source(Path(sys.argv[2]), set(tracked) - {""})
        print("PASS source archive · matches tracked files")
    with TemporaryDirectory() as folder:
        check(Path(sys.argv[1]).resolve() if sys.argv[1:] else ROOT / "dist" / NAME, Path(folder).resolve())
