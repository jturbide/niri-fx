"""Reject color contamination before native fragment motion is measured."""

import importlib.util
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if sys.version_info < (3, 11):
    raise unittest.SkipTest("Pillow requires Python 3.11 or newer")

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
    spec = importlib.util.spec_from_file_location(
        "fragment_drag", ROOT / "scripts/test-fragment-drag.py"
    )
    fragment = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fragment)


class FragmentLandmarkTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "landmarks.png"
        self.bounds = (160, 150, 500, 500)
        self.image = Image.new("RGB", (900, 800), "#252525")
        tile = math.sqrt(500 * 500 / 800)
        origin = (500 - math.ceil(500 / tile) * tile) / 2
        for marker in fragment.LANDMARKS:
            x, y = [
                round(offset + origin + (math.floor((marker[axis] - origin) / tile) + 0.5) * tile)
                for axis, offset in (("x", 160), ("y", 150))
            ]
            self.image.paste(marker["color"], (x - 3, y - 3, x + 4, y + 4))

    def positions(self):
        self.image.save(self.path)
        return fragment.landmark_centroids(self.path, self.bounds)

    def test_unambiguous_fixture_passes_before_motion(self):
        fragment.validate_idle_landmarks(self.positions(), self.bounds)

    def test_colored_text_edge_cannot_be_mistaken_for_fragment_drift(self):
        # A gray software-rendered glyph produced this blue subpixel edge in
        # an actual rejected capture. Its hue matches the far1 marker.
        self.image.paste((100, 148, 177), (230, 276, 231, 291))
        with self.assertRaisesRegex(AssertionError, "contaminated idle fragment landmark.*far1"):
            fragment.validate_idle_landmarks(self.positions(), self.bounds)

    def test_extra_color_is_rejected_even_when_its_centroid_is_unchanged(self):
        marker = fragment.LANDMARKS[0]
        position = self.positions()[marker["name"]]
        x, y = round(position["x"]), round(position["y"])
        self.image.paste(marker["color"], (x - 5, y - 5, x + 6, y + 6))
        with self.assertRaisesRegex(AssertionError, "contaminated idle fragment landmark"):
            fragment.validate_idle_landmarks(self.positions(), self.bounds)


if __name__ == "__main__":
    unittest.main()
