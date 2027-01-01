#!/usr/bin/env python3
"""Run the quick checks for your change and say what GitHub will run."""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ci_scope  # noqa: E402


def git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True)
    return os.fsdecode(result.stdout)


def changed_files(base):
    """Committed, uncommitted and new files since the branch left ``base``."""
    start = git("merge-base", base, "HEAD").strip()
    changed = git("diff", "--name-only", "--no-renames", "-z", start)
    new = git("ls-files", "--others", "--exclude-standard", "-z")
    return sorted({path for path in (changed + new).split("\0") if path})


def default_base():
    for name in ("upstream/main", "origin/main", "main"):
        try:
            git("rev-parse", "--verify", "--quiet", name)
            return name
        except subprocess.CalledProcessError:
            continue
    raise SystemExit("Cannot find main. Pass the branch to compare with: --base NAME")


def tool(name):
    local = ROOT / ".venv/bin" / name
    return str(local) if local.exists() else shutil.which(name)


def commands(full, renderer):
    """Yield (label, command, what is missing)."""
    python = tool("python") or sys.executable
    ruff = tool("ruff")
    setup = None if ruff else "Ruff; see Set up in CONTRIBUTING.md"
    yield "Python style", [ruff, "check", "."], setup
    yield "Python format", [ruff, "format", "--check", "."], setup
    node = None if (ROOT / "node_modules").is_dir() else "npm packages; run npm ci --ignore-scripts"
    yield "Browser code style", ["npm", "run", "--silent", "lint"], node
    yield "Browser code format", ["npm", "run", "--silent", "format:check"], node
    node = None if shutil.which("node") else "Node 22"
    yield "Browser unit tests", ["npm", "--silent", "test"], node
    yield "Docs", [python, "scripts/check-docs.py", "--allow-stale-recordings"], None
    if full:
        yield "Python tests", [python, "scripts/run-tests.py"], None
    if renderer:
        glsl = None if shutil.which("glslangValidator") else "glslangValidator"
        yield "Shaders", [python, "scripts/validate.py", "--require-glsl"], glsl


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Branch to compare with (default: main)")
    parser.add_argument("--fix", action="store_true", help="Fix style and formatting first")
    args = parser.parse_args()
    paths = changed_files(args.base or default_base())
    if not paths:
        print("Nothing has changed.")
        return 0
    full, renderer = ci_scope.required_checks(paths)
    if args.fix:
        if ruff := tool("ruff"):
            subprocess.run([ruff, "check", "--fix", "--quiet", "."], cwd=ROOT)
            subprocess.run([ruff, "format", "--quiet", "."], cwd=ROOT)
        if (ROOT / "node_modules").is_dir():
            subprocess.run(["npm", "run", "--silent", "format", "--", "--log-level=warn"], cwd=ROOT)
    failed, missing = [], []
    for label, command, needs in commands(full, renderer):
        if needs:
            missing.append(f"{label}: needs {needs}")
            continue
        started = time.monotonic()
        result = subprocess.run(
            command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        state = "FAILED" if result.returncode else "ok"
        print(f"{state:6} {label} ({time.monotonic() - started:.0f}s)", flush=True)
        if result.returncode:
            failed.append(label)
            print(result.stdout.rstrip(), flush=True)
    for line in missing:
        print(f"NOT RUN {line}")
    later = []
    if renderer:
        later.append("browser tests (about 5 minutes)")
    if packages := ci_scope.required_packages(paths):
        slow = ci_scope.COMPLETE in packages or ci_scope.DEVELOPMENT in packages
        later.append(f"{', '.join(packages)} on Arch (about {15 if slow else 3} minutes)")
    if ci_scope.native_build(paths):
        later.append("the compositor build and nested tests (about 7 minutes)")
    print("GitHub will also run: " + ("; ".join(later) if later else "nothing slower than this"))
    if failed:
        print("Failed: " + ", ".join(failed))
    elif missing:
        print(f"Passed, but {len(missing)} checks were not run.")
    else:
        print("All quick checks passed.")
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
