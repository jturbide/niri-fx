"""Cleanup removes only bundles that nothing running, selected or shared refers to."""

import json
import shutil
import subprocess
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import test_native_session
import test_native_shared

from niri_fx import native_cleanup, native_session, setup
from niri_fx.documents import effect_document
from niri_fx.effects import PRESETS
from niri_fx.native_customization import apply_native, configure_plan
from niri_fx.profiles import Profile


class NativeCleanupTests(unittest.TestCase):
    setUp = test_native_session.NativeSessionTests.setUp
    save_record = test_native_session.NativeSessionTests.save_record
    plan = test_native_session.NativeSessionTests.plan
    stage = test_native_session.NativeSessionTests.stage

    def recipes(self, *names):
        """Stage a baseline and select one derived recipe after another."""
        result = [self.stage()]
        for name in names:
            plan = configure_plan(self.destination, result[0], effect_document(name, PRESETS[name]))
            apply_native(plan, self.destination, expected=setup.plan_fingerprint(plan))
            result.append(plan["selection"]["selected"])
        return result

    def bundles(self):
        return {path.name for path in (self.destination / "bundles").iterdir()}

    def clean(self, **options):
        plan = native_cleanup.cleanup_plan(self.destination, **options)
        return native_cleanup.apply_cleanup(
            self.destination, expected=plan["plan_sha256"], **options
        )

    def test_history_does_not_duplicate_new_bundle_files(self):
        self.recipes("balanced")
        binary = self.binary.read_bytes()
        copies = [
            path
            for path in (self.destination / "state").rglob("*.after")
            if path.read_bytes() == binary
        ]
        self.assertEqual(copies, [])

    def test_keeps_selection_rollback_and_their_baseline(self):
        baseline, oldest, previous, selected = self.recipes("subtle", "balanced", "vortex")
        plan = native_cleanup.cleanup_plan(self.destination)
        self.assertEqual([item["bundle_id"] for item in plan["remove"]], [oldest])
        self.assertEqual(
            {item["bundle_id"]: item["reasons"] for item in plan["keep"]},
            {selected: ["next-login"], previous: ["rollback"], baseline: ["baseline"]},
        )
        self.assertGreater(plan["reclaimable_bytes"], len(self.binary.read_bytes()))
        self.assertIn(oldest, self.bundles())  # Review changes nothing.
        self.assertTrue(self.clean()["changed"])
        self.assertEqual(self.bundles(), {baseline, previous, selected})
        self.assertFalse((self.destination / "state/cleanup").exists())
        # The kept pair still supports rollback.
        rollback = native_session.rollback_plan(self.destination)
        self.assertEqual(rollback["selection"]["selected"], previous)
        self.assertFalse(self.clean()["changed"])

    def test_explicit_keep_and_unknown_bundle(self):
        _, oldest, *_ = self.recipes("subtle", "balanced", "vortex")
        self.assertFalse(self.clean(keep=[oldest])["changed"])
        with self.assertRaisesRegex(ValueError, "No retained bundle"):
            native_cleanup.cleanup_plan(self.destination, keep=["0" * 64])

    def test_running_executable_is_kept_without_an_advertised_socket(self):
        _, oldest, *_ = self.recipes("subtle", "balanced", "vortex")
        # An unselected session is recognized by its executable alone.
        binary = self.destination / "bundles" / oldest / "bin/niri"
        original = binary.read_bytes()
        # Bash is one self-contained program everywhere. "sleep" can be a multi-call
        # binary that exits at once when it is copied to another name.
        shutil.copyfile(shutil.which("bash"), binary)
        process = subprocess.Popen(
            ["bash", "-c", "read -r _"], executable=binary, stdin=subprocess.PIPE
        )
        self.addCleanup(process.stdin.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        # Popen can return just before /proc shows the new executable.
        deadline = time.monotonic() + 5
        while Path(f"/proc/{process.pid}/exe").readlink() != binary and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertIsNone(process.poll())
        self.assertIn(oldest, native_cleanup._running(self.destination))
        process.kill()
        process.wait()
        binary.write_bytes(original)
        self.assertNotIn(oldest, native_cleanup._running(self.destination))

    def test_session_started_during_removal_puts_the_bundle_back(self):
        _, oldest, *_ = self.recipes("subtle", "balanced", "vortex")
        plan = native_cleanup.cleanup_plan(self.destination)
        with (
            patch.object(native_cleanup, "_running", side_effect=[set(), {oldest}]),
            self.assertRaisesRegex(ValueError, "keeping it"),
        ):
            native_cleanup.apply_cleanup(self.destination, expected=plan["plan_sha256"])
        self.assertEqual(
            native_session.inspect_bundle(self.destination, oldest)["bundle_id"], oldest
        )

    def test_unverified_bundles_and_stale_reviews_change_nothing(self):
        _, oldest, *_ = self.recipes("subtle", "balanced", "vortex")
        reviewed = native_cleanup.cleanup_plan(self.destination)["plan_sha256"]
        (self.destination / "bundles" / oldest / "config.kdl").write_text("edited {}\n")
        plan = native_cleanup.cleanup_plan(self.destination)
        self.assertEqual(plan["remove"], [])
        self.assertIn(
            {"bundle_id": oldest, "reasons": ["could-not-be-verified"]},
            plan["keep"],
        )
        before = self.bundles()
        with self.assertRaisesRegex(ValueError, "plan changed"):
            native_cleanup.apply_cleanup(self.destination, expected=reviewed)
        with self.assertRaisesRegex(ValueError, "expect-plan"):
            native_cleanup.apply_cleanup(self.destination, expected=None)
        self.assertEqual(self.bundles(), before)

    def test_removes_old_history_copies_and_interrupted_leftovers(self):
        self.recipes("balanced")
        # Recreate the duplicate that earlier versions stored beside each change.
        manifest = next(
            path
            for path in (self.destination / "state/selection").glob("*/manifest.json")
            if any(item.get("retained") for item in json.loads(path.read_text())["files"])
        )
        files = json.loads(manifest.read_text())["files"]
        index = next(i for i, item in enumerate(files) if item["target"].endswith("bin/niri"))
        copy = manifest.with_name(f"{index}.after")
        copy.write_bytes(self.binary.read_bytes())
        leftover = self.destination / "state/cleanup/abandoned"
        leftover.mkdir(parents=True)
        plan = native_cleanup.cleanup_plan(self.destination)
        self.assertEqual([item["path"] for item in plan["history_copies"]], [str(copy)])
        self.assertEqual(plan["interrupted_cleanup"], [str(leftover)])
        self.clean()
        self.assertFalse(copy.exists())
        self.assertFalse(Path(leftover).exists())
        self.assertTrue(manifest.exists())


class SharedCleanupTests(unittest.TestCase):
    def test_shared_settings_owner_is_kept(self):
        fixture = test_native_shared.NativeSharedTests("runTest")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        plan = fixture.configure(fixture.adopt(), Profile(open="off"))
        fixture.apply(plan)
        # Only the shared owner records still name the latest bundle.
        selection = fixture.root / "selection.json"
        selection.write_text(json.dumps({"schema": 1, "selected": fixture.base, "previous": None}))
        kept = {
            item["bundle_id"]: item["reasons"]
            for item in native_cleanup.cleanup_plan(fixture.root)["keep"]
        }
        self.assertEqual(kept[plan["selection"]["selected"]], ["shared-settings"])
        self.assertIn("next-login", kept[fixture.base])


if __name__ == "__main__":
    unittest.main()
