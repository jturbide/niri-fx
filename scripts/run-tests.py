#!/usr/bin/env python3
"""Run every Python test module in its own process, several at once."""

import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(path):
    command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", path.name]
    result = subprocess.run(
        command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    match = re.search(r"^Ran (\d+) tests?", result.stdout, re.MULTILINE)
    count = int(match[1]) if match else 0
    # A module that loses all of its tests must fail here, not pass unnoticed.
    return path.name, count, result.returncode == 0 and count > 0, result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be at least 1")
    started = time.monotonic()
    paths = sorted((ROOT / "tests").glob("test_*.py"))
    total, failed = 0, []
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, count, passed, output in pool.map(run, paths):
            total += count
            if not passed:
                failed.append(name)
                print(f"===== {name}\n{output}", flush=True)
    seconds = time.monotonic() - started
    print(f"Ran {total} tests from {len(paths)} modules in {seconds:.1f}s")
    if failed:
        print("FAILED: " + ", ".join(failed))
    return bool(failed) or not paths


if __name__ == "__main__":
    raise SystemExit(main())
