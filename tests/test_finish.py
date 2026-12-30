"""Finishing controls: exact endpoints and untouched recipes that do not use them."""

import re
import unittest
from dataclasses import asdict, replace

from niri_fx.effects import (
    FAMILIES,
    PRESETS,
    _select_sections,
    movement_shader,
    resize_shader,
    shader,
    shader_templates,
)
from niri_fx.model import Effect

FINISHED = {name: style for name, style in PRESETS.items() if style.landing or style.depth}
REPRESENTATIVES = {
    "classic": Effect(
        particles=0, gravity="none", rotation="none", dispersion=0, stagger=0, swirl=0
    ),
    "gravity": Effect(),
    "varied": Effect(size_variation=0.5),
    "shaped": Effect(fragment_shape="triangle"),
    **{name: Effect(family=name) for name in FAMILIES if name != "fragments"},
}


class FinishTests(unittest.TestCase):
    def test_unused_controls_leave_no_trace_in_any_shader(self):
        for name, effect in REPRESENTATIVES.items():
            for opening in (True, False):
                with self.subTest(name=name, opening=opening):
                    source = shader(effect, opening)
                    self.assertNotIn("//@", source)
                    self.assertNotIn("fx_ground", source)
                    self.assertNotIn("FX_DEPTH", source)
                    linear = "1.0 - niri_clamped_progress" if opening else "niri_clamped_progress"
                    self.assertRegex(source, rf"(= |, ){re.escape(linear)}[;,)]")

    def test_documents_saved_before_the_controls_keep_zero(self):
        saved = asdict(Effect())
        del saved["landing"], saved["depth"]
        self.assertEqual(Effect(**saved), Effect())
        self.assertEqual((Effect().landing, Effect().depth), (0, 0))

    def test_finish_never_reaches_resize_or_movement(self):
        self.assertGreater(len(FINISHED), 8)
        for name, effect in FINISHED.items():
            plain = replace(effect, landing=0, depth=0)
            with self.subTest(name=name):
                self.assertNotEqual(shader(effect, True), shader(plain, True))
                if FAMILIES[effect.family]["resize"]:
                    self.assertEqual(resize_shader(effect), resize_shader(plain))
                if FAMILIES[effect.family]["movement"]:
                    self.assertEqual(movement_shader(effect), movement_shader(plain))

    def test_landing_curve_keeps_endpoints_and_never_reverses(self):
        for landing in (0.01, 0.5, 1):
            curve = [p - landing * p * (1 - p) for p in (step / 200 for step in range(201))]
            self.assertEqual((curve[0], curve[-1]), (0, 1))
            self.assertEqual(curve, sorted(curve))

    def test_every_section_is_closed_and_not_nested(self):
        for name, template in shader_templates().items():
            for enabled in ((), ("DEPTH",), ("LANDING",), ("DEPTH", "LANDING")):
                with self.subTest(name=name, enabled=enabled):
                    self.assertNotIn("//@", _select_sections(template, enabled))
        self.assertEqual(
            _select_sections("a\n//@if DEPTH\nb\n//@else\nc\n//@end\nd\n", ()), "a\nc\nd\n"
        )


if __name__ == "__main__":
    unittest.main()
