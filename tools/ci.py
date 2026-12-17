"""Local and hosted checks. M0 success never claims that the runtime is ready."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str) -> None:
    command = [sys.executable, *args]
    print("+ python", *args, flush=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    result = subprocess.run(command, cwd=ROOT, env=env)
    if result.returncode:
        raise SystemExit(result.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m1", action="store_true", help="Require runtime and CLI")
    parser.add_argument("--m2", action="store_true", help="Require M1 and the dual-protocol demonstration")
    parser.add_argument("--m3", action="store_true", help="Require M2 plus real Chromium console acceptance")
    parser.add_argument("--m4", action="store_true", help="Require M3 and local MySQL / Doris integration")
    args = parser.parse_args()
    run("tools/check.py")
    run("-m", "unittest", "discover", "-s", "tests", "-v")
    if not (args.m1 or args.m2 or args.m3 or args.m4) and not (ROOT / "src/dpr/acceptance.py").exists():
        print("M0 ONLY: reference verified. Runtime and CLI not verified.")
        return
    run("tools/check.py", "--runtime")
    run("-m", "tests.portability", "--runtime")
    for product in ("project-overdue", "station-volume"):
        run("-m", "dpr", "validate", f"examples/{product}")
    run("-m", "dpr", "demo")
    print("M1 automated checks passed. Also review the M1-01 to M1-08 evidence.", flush=True)
    if args.m2 or args.m3 or args.m4:
        run("tools/demo_m2.py")
        print("M2 automated checks passed.", flush=True)
    if args.m3 or args.m4:
        run("tools/browser_m3.py")
        print("M3 automated checks passed.", flush=True)
    if args.m4:
        run("tools/lab_m4.py", "all")
        print("M4 local integration checks passed.")


if __name__ == "__main__":
    main()
