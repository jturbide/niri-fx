"""Drawing detail: an opt-in that existing recipes and exports never notice."""

import json
import shutil
import subprocess
import unittest
from dataclasses import asdict, replace
from pathlib import Path

from niri_fx.documents import effect_document, parse_document, retained_document_matches
from niri_fx.effects import FAMILIES, PRESETS, drawn_strips, resize_shader, shader
from niri_fx.model import Effect
from niri_fx.preview import preview_catalog

ROOT = Path(__file__).resolve().parents[1]
STYLES = {
    name: PRESETS[name]
    for name in ("core-detonation", "chaotic-confetti", "triangle-shatter", "shuffled-slats")
}


class LighterDrawingTests(unittest.TestCase):
    def test_older_recipes_keep_full_detail(self):
        self.assertEqual({style.drawing for style in PRESETS.values()}, {"full"})
        document = effect_document("Older recipe", PRESETS["balanced"])
        saved = json.loads(json.dumps(document))
        del saved["effect"]["drawing"]
        self.assertEqual(parse_document(saved)[2], PRESETS["balanced"])
        self.assertTrue(retained_document_matches(saved, document))
        lighter = effect_document("Older recipe", replace(PRESETS["balanced"], drawing="lighter"))
        self.assertFalse(retained_document_matches(saved, lighter))

    def test_resize_and_other_families_never_change(self):
        for name, effect in STYLES.items():
            lighter = replace(effect, drawing="lighter")
            with self.subTest(name=name):
                self.assertNotEqual(shader(effect, True), shader(lighter, True))
                self.assertNotEqual(shader(effect, False), shader(lighter, False))
                self.assertEqual(resize_shader(effect), resize_shader(lighter))
        for family in set(FAMILIES) - {"fragments", "slices"}:
            effect = Effect(family=family)
            with self.subTest(family=family):
                self.assertEqual(
                    shader(effect, True), shader(replace(effect, drawing="lighter"), True)
                )

    def test_strips_never_increase_or_disappear(self):
        for count in range(2, 49):
            strips = drawn_strips(Effect(family="slices", slice_count=count, drawing="lighter"))
            self.assertTrue(2 <= strips <= count, count)
        self.assertEqual(drawn_strips(Effect(family="slices", slice_count=22)), 22)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_browser_generates_the_same_lighter_shaders(self):
        effects = [asdict(replace(style, drawing="lighter")) for style in STYLES.values()]
        effects += [
            asdict(Effect(family="slices", slice_count=count, drawing="lighter"))
            for count in range(2, 49)
        ]
        script = """
const fs = require("node:fs"), vm = require("node:vm");
const { catalog, effects } = JSON.parse(fs.readFileSync(0, "utf8"));
const source = fs.readFileSync("niri_fx/effect-core.js", "utf8");
const core = vm.runInNewContext(source + "\\ncreateEffectCore(catalog)", { catalog });
console.log(JSON.stringify(effects.map((p) => [core.shaderFor(p, true), core.shaderFor(p, false)])));
"""
        result = subprocess.run(
            ["node", "-e", script],
            cwd=ROOT,
            input=json.dumps({"catalog": preview_catalog(Effect()), "effects": effects}),
            capture_output=True,
            text=True,
            check=True,
        )
        expected = [[shader(Effect(**p), True), shader(Effect(**p), False)] for p in effects]
        self.assertEqual(json.loads(result.stdout), expected)


if __name__ == "__main__":
    unittest.main()
