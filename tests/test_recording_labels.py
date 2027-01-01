import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("docs_check_labels", ROOT / "scripts/check-docs.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
REVISION, EARLIER = next(iter(check.EARLIER_RECORDINGS.items()))


class RecordingLabels(unittest.TestCase):
    def clip(self, **changes):
        return {
            "file": "docs/gifs/native.gif",
            "revision": REVISION,
            "patch_sha256": EARLIER["patch_sha256"],
        } | changes

    def errors(self, clip):
        errors = []
        check.recording_sources(clip, errors)
        return errors

    def test_only_exact_earlier_provenance_is_accepted(self):
        self.assertEqual(self.errors(self.clip()), [])
        self.assertIn("does not match", self.errors(self.clip(patch_sha256="0" * 64))[0])
        # Clips claiming any other base still have to match the current patches.
        current = json.loads((ROOT / "experimental/native-compatibility.json").read_text())
        for revision in (current["upstream_revision"], "0" * 40, None):
            self.assertIn("regenerate", self.errors(self.clip(revision=revision))[0])

    def test_only_outdated_clips_may_wait_for_the_next_release(self):
        outdated = self.clip(
            revision=None, sources={"niri_fx/studio.css": "0" * 64}, patch_sha256="0" * 64
        )
        errors, stale = [], []
        check.recording_sources(outdated, errors, stale)
        self.assertEqual((errors, len(stale)), ([], 2))
        self.assertEqual(len(self.errors(outdated)), 2)
        # A clip that never matched its claimed Niri version is wrong, not outdated.
        errors, stale = [], []
        check.recording_sources(self.clip(patch_sha256="0" * 64), errors, stale)
        self.assertEqual((len(errors), stale), (1, []))

    def test_only_one_exact_log_reader_edit_keeps_unrepeatable_clips(self):
        (source, (recorded, current)) = next(iter(check.READS_LOG_ONLY.items()))
        self.assertEqual(hashlib.sha256((ROOT / source).read_bytes()).hexdigest(), current)
        self.assertEqual(self.errors(self.clip(sources={source: recorded})), [])
        self.assertEqual(len(self.errors(self.clip(sources={source: "0" * 64}))), 1)
        newer = self.clip(revision=None, sources={source: recorded})
        self.assertIn(source, "".join(self.errors(newer)))

    def test_generator_edits_need_the_recorded_shader(self):
        clips = json.loads((ROOT / "docs/gifs/scenario-manifest.json").read_text())["clips"]
        recorded = [clip for clip in clips if clip["file"] in check.RECORDED_RESIZE_SHADERS]
        self.assertEqual(len(recorded), len(check.RECORDED_RESIZE_SHADERS))
        generator = {"niri_fx/effects.py": "0" * 64}
        for clip in recorded:
            with self.subTest(clip["file"]):
                self.assertEqual(self.errors(clip | {"sources": generator}), [])
                # Shader files, scripts and other clips keep their exact file hash.
                other = {"niri_fx/shaders/resize-shaped.glsl": "0" * 64}
                self.assertEqual(len(self.errors(clip | {"sources": other})), 1)
                report, sides, preset, strength = check.RECORDED_RESIZE_SHADERS[clip["file"]]
                changed = (report, sides, preset, strength / 2)
                with patch.dict(check.RECORDED_RESIZE_SHADERS, {clip["file"]: changed}):
                    self.assertEqual(len(self.errors(clip | {"sources": generator})), 1)
        self.assertEqual(len(self.errors(self.clip(sources=generator))), 1)

    def test_identical_output_covers_only_the_compared_sources(self):
        source = "niri_fx/shaders/slices.glsl"
        current = hashlib.sha256((ROOT / source).read_bytes()).hexdigest()
        with tempfile.NamedTemporaryFile("w", suffix=".json") as proof:
            change = {"recorded": "1" * 64, "current": current}
            json.dump({"sources": {source: change}}, proof)
            proof.flush()
            with patch.object(check, "IDENTICAL_OUTPUT", proof.name):
                recorded = self.clip(sources={source: "1" * 64})
                self.assertEqual(self.errors(recorded), [])
                # Another starting point, another file or the interface needs recording.
                other = "niri_fx/shaders/glass.glsl"
                self.assertEqual(len(self.errors(self.clip(sources={source: "2" * 64}))), 1)
                self.assertEqual(len(self.errors(self.clip(sources={other: "1" * 64}))), 1)
                workflow = recorded | {"file": "docs/gifs/workflow-library.gif"}
                self.assertEqual(len(self.errors(workflow)), 1)
                # A new link address is invisible, so interface clips stay valid too.
                proof.seek(0)
                proof.truncate()
                json.dump({"sources": {}, "link_targets": {source: change}}, proof)
                proof.flush()
                self.assertEqual(self.errors(workflow), [])
                stale = workflow | {"sources": {source: "2" * 64}}
                self.assertEqual(len(self.errors(stale)), 1)
        with patch.object(check, "IDENTICAL_OUTPUT", "docs/gifs/missing.json"):
            self.assertEqual(len(self.errors(recorded)), 1)

    def test_pages_must_label_earlier_clips(self):
        def labels(text, gifs):
            errors = []
            check.recording_labels({"page.md": (text, gifs)}, [self.clip()], errors)
            return errors

        shown = {"docs/gifs/native.gif"}
        self.assertEqual(len(labels("A native swap.", shown)), 1)
        self.assertEqual(labels("These were recorded on\nNiri 26.04.", shown), [])
        self.assertEqual(labels("No native clip.", {"docs/gifs/other.gif"}), [])


if __name__ == "__main__":
    unittest.main()
