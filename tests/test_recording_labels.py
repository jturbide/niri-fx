import importlib.util
import json
import unittest
from pathlib import Path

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
