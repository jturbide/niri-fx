"""Checks for the shared metadata behind Studio's sliders and Surprise me."""

import json
import unittest

from niri_fx.model import FAMILIES, PARAMETERS
from niri_fx.presets import PRESETS
from niri_fx.quick_tuning import INTENSITY_RULES, MOODS, quick_tuning_documents


class QuickTuningTests(unittest.TestCase):
    def test_intensity_rules_name_supported_fields_inside_their_limits(self):
        covered = set()
        for rule in INTENSITY_RULES:
            with self.subTest(rule=rule):
                specification = PARAMETERS[rule["parameter"]]
                self.assertIn(rule["family"], specification["families"])
                low, high = rule["range"]
                self.assertLess(low, high)
                self.assertLessEqual(specification["limits"][0], low)
                self.assertLessEqual(high, specification["limits"][1])
                for field, value in rule.get("when", {}).items():
                    self.assertIn(value, PARAMETERS[field]["choices"])
                self.assertNotIn(rule["family"], covered, "a general rule must come last")
                if "when" not in rule:
                    covered.add(rule["family"])
        self.assertEqual(covered, set(FAMILIES) - {"iris"})

    def test_moods_use_existing_styles_and_everyday_durations(self):
        for name, mood in MOODS.items():
            with self.subTest(name=name):
                for action in ("open", "close"):
                    self.assertGreaterEqual(len(set(mood[action])), 2)
                    self.assertFalse(set(mood[action]) - set(PRESETS))
                for low, high in mood["hues"]:
                    self.assertTrue(0 <= low < high <= 360)
                low, high = mood["duration"]
                self.assertTrue(PARAMETERS["open_ms"]["limits"][0] <= low < high <= 1200)

    def test_browser_metadata_is_a_fresh_json_copy(self):
        document = quick_tuning_documents()
        self.assertEqual(json.loads(json.dumps(document)), document)
        document["moods"]["quiet"]["open"].clear()
        self.assertTrue(quick_tuning_documents()["moods"]["quiet"]["open"])


if __name__ == "__main__":
    unittest.main()
