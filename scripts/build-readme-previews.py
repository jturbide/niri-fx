#!/usr/bin/env python3
"""Make the small GIFs in the README's "More effects" grid from full recordings."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FULL = "docs/gifs"
SMALL = "docs/gifs/small"
MANIFEST = f"{SMALL}/sources.json"
# The grid shows them 180 pixels wide; the extra width keeps them sharp when scaled.
FILTER = (
    "fps=50/3,scale=240:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];"
    "[b][p]paletteuse=dither=none:diff_mode=rectangle"
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shown():
    """Names of the small previews the README uses."""
    text = (ROOT / "README.md").read_text()
    return sorted(set(re.findall(rf"{SMALL}/([\w-]+)\.gif", text)))


def build(name):
    command = ["ffmpeg", "-v", "error", "-y", "-i", ROOT / FULL / f"{name}.gif"]
    small = ROOT / SMALL / f"{name}.gif"
    subprocess.run([*command, "-filter_complex", FILTER, "-loop", "0", small], check=True)


def record(name):
    return {
        "source_sha256": digest(ROOT / FULL / f"{name}.gif"),
        "sha256": digest(ROOT / SMALL / f"{name}.gif"),
    }


def check():
    """Problems with the committed previews; empty when they match their recordings."""
    names = shown()
    saved = json.loads((ROOT / MANIFEST).read_text())
    files = sorted(path.stem for path in (ROOT / SMALL).glob("*.gif"))
    if not names == files == sorted(saved):
        return ["README previews, files and manifest differ"]
    return [f"README preview is stale: {name}" for name in names if saved[name] != record(name)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="only verify the committed files")
    if parser.parse_args().check:
        errors = check()
        print("\n".join(errors) or "README previews match their recordings")
        return bool(errors)
    (ROOT / SMALL).mkdir(exist_ok=True)
    names = shown()
    for path in (ROOT / SMALL).glob("*.gif"):
        if path.stem not in names:
            path.unlink()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(build, names))
    manifest = json.dumps({name: record(name) for name in names}, indent=2)
    (ROOT / MANIFEST).write_text(manifest + "\n")
    total = sum((ROOT / SMALL / f"{name}.gif").stat().st_size for name in names)
    print(f"Wrote {len(names)} previews, {total / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
