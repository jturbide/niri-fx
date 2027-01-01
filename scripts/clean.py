#!/usr/bin/env python3
"""List leftovers of finished work: merged branches, old copies and build output.

Nothing is deleted without --delete. Uncommitted, untracked and unmerged work always
stays, and so does everything inside a folder that contains a file named .keep.
"""

import argparse
import contextlib
import functools
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from lib.native_build import STACKS  # noqa: E402
from lib.native_candidates import disk_usage  # noqa: E402

# Folders that recorders, nested tests and browser tests create with a random suffix.
SCRATCH = re.compile(
    r"(scenario|combo-showcases|studio-workflow|fragment-preview-recording|action-choices"
    r"|library-workflow|pointer-preview|portable-recipe|readme-gifs|collections-test"
    r"|action-set-test)-\w{6,8}"
)
# Ignored files that a command makes again. Any other ignored file keeps its checkout.
GENERATED = re.compile(
    r"(.*/)?(node_modules|__pycache__|\.venv|\.ruff_cache|[^/]+\.egg-info)/?"
    r"|(.*/)?[^/]+\.py[co]|(build|dist)/"
    rf"|artifacts/({SCRATCH.pattern}|adoption-path|native-build-cache"
    r"|[\w-]+\.png|browser-checks\.json)"
)
DISTRIBUTION = re.compile(r"niri_fx-.+\.(whl|tar\.gz)|SHA256SUMS")
# Builds read the toolchain, and limit the size of their cache themselves.
IN_USE = {"toolchain", "native-build-cache"}
# A missing commit must not start a download in a partial clone.
GIT_ENV = os.environ | {"GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"}


def git(folder, *args, stdin=None, timeout=None):
    command = ["git", "-C", str(folder), *args]
    data = None if stdin is None else "\n".join(stdin).encode() + b"\n"
    pipe = subprocess.PIPE
    with subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL if data is None else pipe,
        stdout=pipe,
        stderr=pipe,
        env=GIT_ENV,
        start_new_session=timeout is not None,
    ) as process:
        try:
            output, errors = process.communicate(data, timeout)
        except subprocess.TimeoutExpired:
            # Git's own ssh process would otherwise keep waiting.
            os.killpg(process.pid, signal.SIGKILL)
            raise
    if process.returncode:
        raise subprocess.CalledProcessError(process.returncode, command, output, errors)
    return os.fsdecode(output)


def merged_heads(root):
    """Last commit of each merged pull request. Squash merges hide these from Git."""
    command = ["gh", "pr", "list", "--state=merged", "--limit=1000", "--json=headRefOid"]
    try:
        result = subprocess.run(command, cwd=root, capture_output=True, check=True, timeout=60)
        return {item["headRefOid"] for item in json.loads(result.stdout)}
    except (OSError, subprocess.SubprocessError, ValueError):
        print("Cannot ask gh for merged pull requests, so squash-merged work is kept.")
        return set()


@functools.cache
def native_builder():
    spec = importlib.util.spec_from_file_location(
        "native_builder", ROOT / "scripts/build-niri-movement.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@dataclass
class Leftover:
    kind: str
    name: str
    path: Path | None
    problem: Callable[[], str | None]  # why it must stay; asked again before deleting
    delete: Callable[[], None]


class Cleaner:
    def __init__(self, checkout, *, days=7, merged=()):
        common = git(checkout, "rev-parse", "--path-format=absolute", "--git-common-dir")
        # Linked worktrees share the main checkout's branches and artifacts/.
        self.root = Path(common.strip()).parent
        self.occupied = {Path(checkout).resolve(), Path.cwd().resolve()}
        self.oldest = time.time() - days * 86400
        self.merged = set(merged)
        self.main = self.find_main()
        self.first = git(self.root, "rev-list", "--max-parents=0", self.main).split()

    def find_main(self):
        remotes = git(self.root, "remote").split()
        for remote in ("upstream", "origin"):
            if remote not in remotes:
                continue
            try:
                git(
                    self.root,
                    "fetch",
                    "--quiet",
                    "--prune",
                    "--no-auto-maintenance",
                    remote,
                    timeout=30,
                )
            except subprocess.SubprocessError:
                print(f"Cannot reach {remote}; using its last known state.")
            with contextlib.suppress(subprocess.CalledProcessError):
                return git(
                    self.root, "rev-parse", "--verify", f"refs/remotes/{remote}/main"
                ).strip()
        raise SystemExit("Cannot find main on the upstream or origin remote.")

    # What makes something safe to delete

    def known(self, repository, commits):
        found = git(repository, "cat-file", "--batch-check", stdin=commits).splitlines()
        return [line.split()[0] for line in found if line.split()[1] == "commit"]

    def is_merged(self, commit, repository):
        if commit in self.merged:
            return True
        # An older release clone may not have today's main, so ask this one as well.
        for place in (self.root, repository):
            if self.known(place, [commit]):
                done = ["^" + item for item in self.known(place, [self.main, *self.merged])]
                if done and not git(place, "rev-list", "-n1", "--stdin", stdin=[commit, *done]):
                    return True
        return False

    def is_recent(self, path):
        for folder, folders, names in os.walk(path):
            names = ["", *names]
            if "HEAD" in names and "objects" in folders:
                # Looking at a repository, as the checks below do, touches these.
                # New commits and checkouts still show in logs/ and in the files.
                folders[:] = [name for name in folders if name != "objects"]
                names = [name for name in names if name not in ("", "index")]
            for name in names:
                with contextlib.suppress(FileNotFoundError):
                    if os.lstat(os.path.join(folder, name)).st_mtime > self.oldest:
                        return True
        return False

    def moved_recently(self, log):
        """Ask the reflog itself; Git's maintenance rewrites the file at any time."""
        if not log.exists():
            return "recent"
        entries = log.read_text(errors="replace").splitlines()
        moved = re.search(r"> (\d+) [+-]\d{4}(\t|$)", entries[-1]) if entries else None
        return "recent" if moved and int(moved[1]) > self.oldest else None

    def waiting(self, path):
        if any(place.is_relative_to(path) for place in self.occupied):
            return "in use"
        folders = [path, *path.parents]
        if self.root in folders:
            folders = folders[: folders.index(self.root)]
        if any((folder / ".keep").exists() for folder in folders):
            return "marked .keep"
        return "recent" if self.is_recent(path) else None

    def checkout_problem(self, path, *, clone):
        """Find work in a copy of this repository that exists nowhere else."""
        private = Path(git(path, "rev-parse", "--absolute-git-dir").strip())
        if reason := self.waiting(path) or self.moved_recently(private / "logs/HEAD"):
            return reason
        if any(
            (private / name).exists()
            for name in ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "locked")
        ):
            return "locked or in the middle of a Git operation"
        status = git(path, "status", "--porcelain", "-z", "--ignored", "--no-renames", "-unormal")
        for entry in filter(None, status.split("\0")):
            state, name = entry[:2], entry[3:]
            if state != "!!":
                return f"uncommitted {name}"
            # Git reports only the folder when everything in it is ignored.
            inside = [name]
            if name == "artifacts/":
                inside = [f"artifacts/{item.name}" for item in (path / name).iterdir()]
            for item in inside:
                if item == "artifacts/native-builds":
                    for attempt in (path / item).iterdir():
                        if reason := self.attempt_problem(attempt):
                            return f"{attempt.relative_to(path)}: {reason}"
                elif not GENERATED.fullmatch(item):
                    return f"ignored file {item}"
        refs = ["HEAD"]
        if clone:
            if (private / "worktrees").is_dir() and any((private / "worktrees").iterdir()):
                return "has its own worktrees"
            names = git(path, "for-each-ref", "--format=%(refname)").split()
            refs += [name for name in names if not name.startswith("refs/remotes/")]
        for ref in refs:
            try:
                commit = git(path, "rev-parse", "--verify", ref + "^{commit}").strip()
            except subprocess.CalledProcessError:
                return f"has {ref}"
            if not self.is_merged(commit, path):
                return f"unmerged work in {ref.removeprefix('refs/heads/')}"
        return None

    def attempt_problem(self, path):
        """A build's Niri source must be exactly the pinned commit and its patches."""
        if reason := self.waiting(path):
            return reason
        source, manifest = path / "source", path / "manifest.json"
        variant = json.loads((path / "attempt.json").read_text())["variant"]
        patches = [path / "patches" / name for name in STACKS[variant]]
        if {item.name for item in (path / "patches").iterdir()} != {item.name for item in patches}:
            return "unknown patches"
        if git(source, "for-each-ref", "refs/heads", "refs/stash"):
            return "has a local branch or stash"
        if manifest.exists():
            revision = json.loads(manifest.read_text())["revision"]
        else:
            # Without a manifest, the one shallow commit is the one that was fetched.
            revision = (source / ".git/shallow").read_text().strip()
        try:
            native_builder().apply_patches(source, revision, patches, verify_only=True)
        except SystemExit:
            head = git(source, "rev-parse", "HEAD").strip()
            if head != revision or git(source, "status", "--porcelain", "-unormal"):
                return "edited Niri source"
        return None

    # Where leftovers are

    def worktrees(self):
        for block in git(self.root, "worktree", "list", "--porcelain").split("\n\n")[1:]:
            fields = dict(line.partition(" ")[::2] for line in block.splitlines())
            path = Path(fields.get("worktree", ""))
            if not fields or "prunable" in fields or not path.is_dir():
                continue
            yield (
                fields.get("branch", ""),
                Leftover(
                    "Worktree",
                    self.short(path),
                    path,
                    lambda path=path: self.checkout_problem(path, clone=False),
                    lambda path=path: git(self.root, "worktree", "remove", str(path)),
                ),
            )

    def branches(self, free):
        """``free`` holds branches whose only checkout is about to go."""
        fields = "--format=%(refname) %(objectname) %(worktreepath)"
        for line in git(self.root, "for-each-ref", fields, "refs/heads").splitlines():
            ref, commit, place = line.split(" ", 2)
            name = ref.removeprefix("refs/heads/")
            if name == "main" or (place and ref not in free):
                continue

            def problem(ref=ref, commit=commit):
                if git(self.root, "rev-parse", ref).strip() != commit:
                    return "changed"
                if commit in self.merged:
                    return None
                if not self.is_merged(commit, self.root):
                    return "unmerged work"
                # It may be a new branch without commits yet.
                log = self.root / ".git/logs" / ref
                return self.moved_recently(log)

            yield Leftover(
                "Branch",
                f"{name} ({commit[:12]})",
                None,
                problem,
                lambda name=name: git(self.root, "branch", "-D", "--", name),
            )

    def folders(self):
        for name in ("build", "dist"):
            path = self.root / name
            if path.is_dir() and not path.is_symlink():
                names = [item.name for item in path.iterdir()]
                expected = DISTRIBUTION if name == "dist" else re.compile(r"lib.*|bdist\..*")
                if names and all(expected.fullmatch(item) for item in names):
                    yield self.folder("Package build", path)
        if (self.root / "artifacts").is_dir():
            yield from self.search(self.root / "artifacts", 1)

    def folder(self, kind, path, problem=None):
        return Leftover(
            kind,
            self.short(path),
            path,
            problem or (lambda: self.waiting(path)),
            lambda: shutil.rmtree(path),
        )

    def search(self, parent, depth):
        children = [item for item in sorted(parent.iterdir()) if not item.is_symlink()]
        children = [item for item in children if item.is_dir()]
        if depth == 1:
            children = [item for item in children if item.name not in IN_USE]
        attempts = []
        for path in children:
            names = {item.name for item in path.iterdir()}
            if ".git" in names:
                # Worktrees are listed by Git. Other projects' clones are not ours.
                if (path / ".git").is_dir() and self.known(path, self.first):
                    check = lambda path=path: self.checkout_problem(path, clone=True)  # noqa: E731
                    yield self.folder("Copy", path, check)
            elif "attempt.json" in names:
                attempts.append(path)
            elif "CACHEDIR.TAG" in names:
                yield self.folder("Build cache", path)
            elif names and all(DISTRIBUTION.fullmatch(name) for name in names):
                yield self.folder("Package build", path)
            elif depth == 1 and SCRATCH.fullmatch(path.name):
                yield self.folder("Test or recording", path)
            elif depth < 4:
                yield from self.search(path, depth + 1)
        # Keep the newest finished build; the nested tests need one.
        built = [path for path in attempts if (path / "manifest.json").exists()]
        newest = max(built, key=lambda path: (path / "manifest.json").stat().st_mtime, default=None)
        for path in attempts:
            if path != newest:
                check = lambda path=path: self.attempt_problem(path)  # noqa: E731
                yield self.folder("Niri build", path, check)
            elif (path / "target").is_dir():
                yield self.folder("Build cache", path / "target")

    def short(self, path):
        return str(path.relative_to(self.root)) if path.is_relative_to(self.root) else str(path)

    def find(self, limits=()):
        """Return (leftovers, [(leftover, reason to keep it)])."""
        ready, kept, free = [], [], set()

        def sort(item):
            inside = item.path and any(item.path.is_relative_to(limit) for limit in limits)
            if limits and not inside:
                return False
            reason = explain(item)
            if reason:
                kept.append((item, reason))
            else:
                ready.append(item)
            return not reason

        for branch, item in self.worktrees():
            if sort(item):
                free.add(branch)
        for item in self.branches(free):
            sort(item)
        for item in self.folders():
            sort(item)
        return ready, kept


def explain(item):
    """Keep whatever cannot be checked."""
    try:
        return item.problem()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as error:
        return f"could not be checked ({type(error).__name__})"


def size(item):
    amount = disk_usage(item.path) if item.path else 0
    return amount, f"{amount / 1024**3:6.1f} GB" if amount >= 1024**3 / 10 else (
        f"{amount / 1024**2:6.1f} MB" if item.path else " " * 9
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="Look only inside these folders")
    parser.add_argument("--delete", action="store_true", help="Delete what is listed")
    parser.add_argument(
        "--days", type=float, default=7, help="Keep files changed in this many days (default: 7)"
    )
    args = parser.parse_args(argv)
    cleaner = Cleaner(ROOT, days=args.days, merged=merged_heads(ROOT))
    ready, kept = cleaner.find([path.resolve() for path in args.paths])
    total, failed = 0, False
    for item in ready:
        amount, text = size(item)
        state = ""
        if args.delete:
            try:
                # Minutes may have passed since the search.
                if reason := explain(item):
                    state, amount = f"  kept: {reason}", 0
                else:
                    item.delete()
                    state = "  deleted"
            except (OSError, subprocess.SubprocessError) as error:
                detail = getattr(error, "stderr", None)
                detail = os.fsdecode(detail).strip() if detail else str(error)
                state, amount, failed = f"  FAILED: {detail}", 0, True
        total += amount
        print(f"{text}  {item.kind:17}  {item.name}{state}", flush=True)
    for item, reason in kept:
        if reason != "recent":
            print(f"     kept  {item.kind:17}  {item.name}: {reason}")
    recent = sum(reason == "recent" for _, reason in kept)
    if recent:
        print(f"{recent} more changed in the last {args.days:g} days.")
    if not ready:
        print("Nothing to delete.")
    elif args.delete:
        print(f"Freed about {total / 1024**3:.1f} GB.")
    else:
        print(f"About {total / 1024**3:.1f} GB. Add --delete to delete these {len(ready)} items.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
