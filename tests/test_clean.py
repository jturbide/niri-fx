"""The cleanup command removes finished copies and never the only copy of work."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("clean_test", ROOT / "scripts/clean.py")
clean = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = clean
spec.loader.exec_module(clean)


class CleanTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="nirifx clean tests ")
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name).resolve()
        settings = {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }
        for values in (os.environ, clean.GIT_ENV):
            change = patch.dict(values, settings)
            change.start()
            self.addCleanup(change.stop)
        self.remote, self.repo = base / "remote.git", base / "repo"
        self.git(base, "init", "-q", "--bare", "-b", "main", self.remote)
        self.git(base, "init", "-q", "-b", "main", self.repo)
        (self.repo / ".gitignore").write_text("artifacts/\nnode_modules/\ndist/\n.env\n")
        self.commit(self.repo, "start")
        self.git(self.repo, "remote", "add", "origin", self.remote)
        self.git(self.repo, "push", "-q", "origin", "main")
        self.artifacts = self.repo / "artifacts"
        self.artifacts.mkdir()

    def git(self, folder, *args):
        return subprocess.run(
            ["git", "-C", folder, *args], check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(self, folder, text):
        (folder / f"{text}.txt").write_text(text)
        self.git(folder, "add", ".")
        self.git(folder, "commit", "-qm", text)
        return self.git(folder, "rev-parse", "HEAD")

    def squash_merge(self, branch):
        """Put the same change on main as a different commit, as GitHub does."""
        self.git(self.repo, "merge", "-q", "--squash", branch)
        self.git(self.repo, "commit", "-qm", f"{branch} (#1)")
        self.git(self.repo, "push", "-q", "origin", "main")

    def clone(self, name):
        self.git(self.artifacts, "clone", "-q", self.remote, name)
        return self.artifacts / name

    def find(self, *, days=0, merged=(), limits=()):
        # Files made a moment ago must count as older than "0 days".
        with patch.object(clean.time, "time", return_value=time.time() + 5):
            cleaner = clean.Cleaner(self.repo, days=days, merged=merged)
        ready, kept = cleaner.find(limits)
        return {item.name: item for item in ready}, {item.name: reason for item, reason in kept}

    def test_squash_merged_branch_goes_and_later_work_stays(self):
        self.git(self.repo, "switch", "-qc", "done")
        merged = self.commit(self.repo, "feature")
        self.git(self.repo, "switch", "-qc", "continued")
        later = self.commit(self.repo, "later")
        self.git(self.repo, "switch", "-q", "main")
        self.squash_merge("done")
        done, continued = f"done ({merged[:12]})", f"continued ({later[:12]})"

        ready, kept = self.find()
        self.assertEqual(ready, {})
        self.assertEqual(kept, {done: "unmerged work", continued: "unmerged work"})

        ready, kept = self.find(merged=[merged], days=7)
        self.assertEqual(list(ready), [done])
        self.assertEqual(kept, {continued: "unmerged work"})
        ready[done].delete()
        self.assertEqual(
            self.git(self.repo, "branch", "--format=%(refname:short)").split(),
            ["continued", "main"],
        )

    def test_new_and_checked_out_branches_stay(self):
        self.git(self.repo, "branch", "fresh")
        self.assertEqual(list(self.find(days=7)[1].values()), ["recent"])
        self.assertEqual(len(self.find()[0]), 1)
        self.git(self.repo, "switch", "-q", "fresh")
        self.assertEqual(self.find(), ({}, {}))

    def test_finished_worktree_and_its_branch_go_together(self):
        place = self.artifacts / "task/source"
        self.git(self.repo, "worktree", "add", "-q", "-b", "task", place)
        merged = self.commit(place, "task")
        (place / "node_modules").mkdir()
        (place / "node_modules/package.js").write_text("generated")
        name = "artifacts/task/source"

        self.assertEqual(self.find()[1], {name: "unmerged work in HEAD"})
        self.assertEqual(self.find(merged=[merged], days=7)[1], {name: "recent"})
        (place / ".env").write_text("local setting")
        self.assertEqual(self.find(merged=[merged])[1], {name: "ignored file .env"})
        (place / ".env").unlink()
        (place / "notes.md").write_text("not added yet")
        self.assertEqual(self.find(merged=[merged])[1], {name: "uncommitted notes.md"})
        (place / "notes.md").unlink()
        self.git(self.repo, "worktree", "lock", place)
        self.assertIn("locked", self.find(merged=[merged])[1][name])
        self.git(self.repo, "worktree", "unlock", place)

        ready, kept = self.find(merged=[merged])
        self.assertEqual(list(ready), [name, f"task ({merged[:12]})"])
        self.assertEqual(kept, {})
        for item in ready.values():
            self.assertIsNone(clean.explain(item))
            item.delete()
        self.assertFalse(place.exists())
        self.assertEqual(self.git(self.repo, "branch", "--format=%(refname:short)"), "main")

    def test_copies_with_any_local_work_stay(self):
        for name in ("finished", "branch", "stash", "file", "nested", "marked"):
            self.clone(name)
        self.git(self.artifacts / "branch", "switch", "-qc", "side")
        self.commit(self.artifacts / "branch", "side")
        self.git(self.artifacts / "branch", "switch", "-q", "main")
        (self.artifacts / "stash/start.txt").write_text("changed")
        self.git(self.artifacts / "stash", "stash", "-q")
        (self.artifacts / "file/start.txt").write_text("changed")
        (self.artifacts / "nested/artifacts/scenario-abcd1234").mkdir(parents=True)
        (self.artifacts / "nested/artifacts/plan.md").write_text("a note")
        (self.artifacts / "marked/.keep").touch()
        # Another project's repository is never ours to judge.
        self.git(self.artifacts, "init", "-q", "other")

        ready, kept = self.find()
        self.assertEqual(list(ready), ["artifacts/finished"])
        self.assertEqual(
            kept,
            {
                "artifacts/branch": "unmerged work in side",
                "artifacts/stash": "unmerged work in refs/stash",
                "artifacts/file": "uncommitted start.txt",
                "artifacts/nested": "ignored file artifacts/plan.md",
                "artifacts/marked": "marked .keep",
            },
        )
        # Work that appears after the list was made still counts.
        (self.artifacts / "finished/new.txt").write_text("new")
        self.assertEqual(clean.explain(ready["artifacts/finished"]), "uncommitted new.txt")

    def test_build_output_is_recognized_by_its_content(self):
        def write(path, text=""):
            path = self.repo / path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

        write("dist/niri_fx-1.0.tar.gz")
        write("artifacts/release/dist/niri_fx-1.0-py3-none-any.whl")
        write("artifacts/release/dist/SHA256SUMS")
        write("artifacts/release/pkg/niri-fx-1.0.pkg.tar.zst")
        write("artifacts/release/notes/niri_fx-1.0.tar.gz")
        write("artifacts/release/notes/notes.md")
        write("artifacts/lab/target/CACHEDIR.TAG")
        write("artifacts/toolchain/CACHEDIR.TAG")
        write("artifacts/native-build-cache/CACHEDIR.TAG")
        write("artifacts/scenario-a1b2c3d4/niri.log")
        write("artifacts/scenario-notes-for-later/plan.md")
        (self.artifacts / "linked").symlink_to(self.artifacts / "lab/target")
        expected = {
            "dist",
            "artifacts/release/dist",
            "artifacts/lab/target",
            "artifacts/scenario-a1b2c3d4",
        }
        self.assertEqual(set(self.find()[0]), expected)
        self.assertEqual(self.find(days=7)[0], {})
        limited = self.find(limits=[self.artifacts / "release"])[0]
        self.assertEqual(list(limited), ["artifacts/release/dist"])

    def attempt(self, name, *, built, place=None):
        """A build attempt with no patches, made from a shallow fetch."""
        path = (place or self.repo) / "artifacts/native-builds" / name
        source = path / "source"
        (path / "patches").mkdir(parents=True)
        self.git(path, "init", "-q", source)
        self.git(source, "fetch", "-q", "--depth=1", self.remote.as_uri(), "main")
        self.git(source, "checkout", "-q", "--detach", "FETCH_HEAD")
        (path / "attempt.json").write_text(json.dumps({"variant": "unmodified"}))
        if built:
            revision = self.git(source, "rev-parse", "HEAD")
            (path / "manifest.json").write_text(json.dumps({"revision": revision}))
        return path

    def test_newest_niri_build_and_edited_sources_stay(self):
        self.commit(self.repo, "second")
        self.git(self.repo, "push", "-q", "origin", "main")
        old = self.attempt("old", built=True)
        os.utime(old / "manifest.json", (1, 1))
        newest = self.attempt("newest", built=True)
        (newest / "target").mkdir()
        self.attempt("failed", built=False)
        edited = self.attempt("edited", built=False)
        (edited / "source/start.txt").write_text("an experiment")
        committed = self.attempt("committed", built=False)
        self.commit(committed / "source", "experiment")

        ready, kept = self.find()
        folder = "artifacts/native-builds/"
        self.assertEqual(set(ready), {folder + "old", folder + "failed", folder + "newest/target"})
        self.assertEqual(
            kept,
            {
                folder + "edited": "edited Niri source",
                folder + "committed": "edited Niri source",
            },
        )

    def test_checking_a_patched_build_does_not_make_it_recent(self):
        attempt = self.attempt("patched", built=False)
        source, patches = attempt / "source", attempt / "patches"
        (source / "start.txt").write_text("patched")
        self.git(source, "add", ".")
        change = self.git(source, "diff", "HEAD", "--binary", "--full-index") + "\n"
        for name in clean.STACKS["movement"]:
            (patches / name).write_text(change)
        (attempt / "attempt.json").write_text(json.dumps({"variant": "movement"}))
        # Two weeks old, and listed once before it is deleted.
        for path in (attempt, *attempt.rglob("*")):
            os.utime(path, (time.time() - 14 * 86400,) * 2)
        for _ in range(2):
            ready, kept = self.find(days=7)
            self.assertEqual(kept, {})
            self.assertEqual(list(ready), ["artifacts/native-builds/patched"])

    def test_git_maintenance_does_not_make_old_work_recent(self):
        place = self.artifacts / "task/source"
        old = str(int(time.time()) - 14 * 86400) + " +0000"
        with patch.dict(os.environ, {"GIT_COMMITTER_DATE": old}):
            self.git(self.repo, "branch", "idle")
            self.git(self.repo, "worktree", "add", "-q", "-b", "task", place)
            merged = self.commit(place, "task")
        for path in (place, *place.rglob("*")):
            os.utime(path, (time.time() - 14 * 86400,) * 2)
        # This rewrites every reflog, so the files themselves are new again.
        self.git(self.repo, "reflog", "expire", "--expire=90.days", "--all")
        ready, kept = self.find(merged=[merged], days=7)
        self.assertEqual(kept, {})
        self.assertEqual(len(ready), 3)

    def test_unreachable_remote_leaves_no_process_behind(self):
        marker = self.repo.parent / "pid"
        # The shell stands in for ssh, which Git starts as its own child.
        helper = f"!echo $$ > '{marker}'; exec sleep 60; :"
        with self.assertRaises(subprocess.TimeoutExpired):
            clean.git(self.repo, "-c", f"alias.stall={helper}", "stall", timeout=1)
        status = Path("/proc", marker.read_text().strip(), "stat")
        # A container may never collect a killed process, which then stays listed as a zombie.
        with self.assertRaises((FileNotFoundError, ProcessLookupError)):
            for _ in range(50):
                if status.read_text().rpartition(")")[2].split()[0] == "Z":
                    raise ProcessLookupError
                time.sleep(0.1)

    def test_copy_with_niri_builds_goes_only_when_they_are_unedited(self):
        copy = self.clone("copy")
        attempt = self.attempt("one", built=True, place=copy)
        self.assertEqual(list(self.find()[0]), ["artifacts/copy"])
        (attempt / "source/start.txt").write_text("an experiment")
        reason = "artifacts/native-builds/one: edited Niri source"
        self.assertEqual(self.find()[1], {"artifacts/copy": reason})

    def test_command_lists_by_default_and_deletes_on_request(self):
        finished = self.clone("finished")
        with (
            patch.object(clean, "ROOT", self.repo),
            patch.object(clean, "merged_heads", return_value=set()),
            patch.object(clean.time, "time", return_value=time.time() + 5),
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            self.assertEqual(clean.main(["--days", "0"]), 0)
            self.assertTrue(finished.exists())
            self.assertIn("Add --delete", output.getvalue())
            self.assertEqual(clean.main(["--days", "0", "--delete"]), 0)
        self.assertFalse(finished.exists())
        self.assertIn("deleted", output.getvalue())


if __name__ == "__main__":
    unittest.main()
