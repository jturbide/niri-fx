"""Package upgrades preserve recipes, shared settings and recovery choices."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import test_native_install

from niri_fx import native_customization, native_session, native_shared, setup
from niri_fx.documents import (
    LATER_SETTINGS,
    effect_document,
    parse_document,
    retained_document_matches,
)
from niri_fx.model import Effect
from niri_fx.native_upgrade import upgrade_plan
from niri_fx.profiles import Profile
from niri_fx.storage import digest

# Written by NiriFX 0.24.0, before Soft landing and the material settings existed.
OLDER_RECIPE = json.loads((Path(__file__).parent / "fixtures/session-recipe-0.24.json").read_text())


class NativeUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_native_install.NativeInstallTests("runTest")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.candidate = self.fixture.candidate
        original = self.fixture.plan()
        self.fixture.apply(original)
        self.original = original["selection"]["bundle_id"]

    def apply(self, plan):
        return setup.apply_plan(plan, self.root / "state/selection", setup.plan_fingerprint(plan))

    def newer_candidate(self):
        fixture = self.fixture.fixture
        fixture.binary.write_bytes(b"new synthetic executable, never run\n")
        fixture.record["binary_sha256"] = digest(fixture.binary.read_bytes())
        fixture.save_record()

    def customize(self):
        document = effect_document("My settings", Profile(open=Effect(), close="off", swap="off"))
        plan = native_customization.configure_plan(self.root, self.original, document)
        self.apply(plan)
        return native_session.inspect_bundle(self.root, plan["selection"]["bundle_id"])

    def test_plain_upgrade_retains_previous_and_validates_new_binary(self):
        old = native_session.inspect_bundle(self.root, self.original)
        self.newer_candidate()
        plan = upgrade_plan(self.root, self.candidate)
        self.assertEqual(plan["selection"]["previous"], self.original)
        self.assertFalse(Path(plan["validation_binary"]).exists())
        self.apply(plan)
        new = native_session.inspect_bundle(self.root, plan["selection"]["bundle_id"])
        self.assertNotEqual(old["binary_sha256"], new["binary_sha256"])
        self.assertEqual(Path(old["config"]).read_bytes(), Path(new["config"]).read_bytes())
        self.fixture.validator.assert_called_with(new["config"], new["binary"])
        self.assertEqual(upgrade_plan(self.root, self.candidate)["changes"], [])
        self.apply(native_session.rollback_plan(self.root))
        self.assertEqual(native_session.load_selection(self.root)["selected"], self.original)

    def test_customization_and_baseline_bytes_survive_without_preset_regeneration(self):
        old = self.customize()
        original_files = native_customization._owned_files(old)
        self.newer_candidate()
        plan = upgrade_plan(self.root, self.candidate)
        self.apply(plan)
        new = native_session.inspect_bundle(self.root, plan["selection"]["bundle_id"])
        files = native_customization._owned_files(new)
        receipt = json.loads(original_files["bundle.json"])
        for name in [*receipt["config_files"], native_customization.BASELINE_ROOT]:
            self.assertEqual(files[name], original_files[name])
        self.assertEqual(old["customization"], new["customization"])
        # Subsequent editing still resolves the retained baseline on the new build.
        edit = native_customization.configure_plan(
            self.root, new["bundle_id"], effect_document("Preserve", Profile())
        )
        self.apply(edit)
        edited = native_session.inspect_bundle(self.root, edit["selection"]["bundle_id"])
        self.assertEqual(edited["binary_sha256"], new["binary_sha256"])

    def test_shared_upgrade_keeps_effects_and_current_external_settings(self):
        old = self.customize()
        config = self.fixture.fixture.config
        stock = config.parent / "stock-niri"
        stock.write_bytes(b"synthetic stock validator, never run")
        stock.chmod(0o755)
        shared_plan = native_shared.share_plan(
            self.root, old["bundle_id"], config, stock_binary=stock
        )
        self.apply(shared_plan)
        old = native_session.inspect_bundle(self.root, shared_plan["selection"]["bundle_id"])
        assets = native_shared._assets(old)
        config.write_bytes(config.read_bytes().replace(b"animations {}", b"layout { gaps 17; }"))
        source_bytes = config.read_bytes()
        self.newer_candidate()
        plan = upgrade_plan(self.root, self.candidate)
        self.assertEqual(config.read_bytes(), source_bytes)
        self.assertEqual(plan["selection"]["base_bundle"], old["bundle_id"])
        self.assertFalse(Path(plan["validation_binary"]).exists())
        self.apply(plan)
        new = native_session.inspect_bundle(self.root, plan["selection"]["bundle_id"])
        self.assertEqual(config.read_bytes(), source_bytes)
        self.assertEqual(new["customization"], old["customization"])
        self.assertNotEqual(new["config"], old["config"])
        self.assertEqual(native_shared._assets(new)["stock"], assets["stock"])
        self.assertEqual(native_shared._assets(new)["native"], assets["native"])
        self.assertEqual(native_shared.inspect_settings(new)["status"], "current")
        self.assertEqual(upgrade_plan(self.root, self.candidate)["changes"], [])
        self.apply(native_session.rollback_plan(self.root))
        rollback = native_session.inspect_bundle(
            self.root, native_session.load_selection(self.root)["selected"]
        )
        self.assertEqual(rollback["binary_sha256"], old["binary_sha256"])
        self.assertEqual(config.read_bytes(), source_bytes)

    def older_release(self):
        """Retain documents exactly as the release that wrote the fixture did."""

        def older(document):
            name, _, effect = parse_document(document)
            result = effect_document(name, effect)
            for action in result["actions"].values():
                if isinstance(action, dict):
                    for key in LATER_SETTINGS:
                        action.pop(key)
            return result, effect

        return patch("niri_fx.native_customization._document", older)

    def test_session_settings_saved_by_an_older_release_survive_the_update(self):
        with self.older_release():
            plan = native_customization.configure_plan(self.root, self.original, OLDER_RECIPE)
            self.apply(plan)
        old = native_session.inspect_bundle(self.root, plan["selection"]["bundle_id"])
        # The stored text stays readable by the older tools after a rollback.
        self.assertEqual(old["customization"]["document"], OLDER_RECIPE)
        original_files = native_customization._owned_files(old)
        self.newer_candidate()
        upgrade = upgrade_plan(self.root, self.candidate)
        self.apply(upgrade)
        new = native_session.inspect_bundle(self.root, upgrade["selection"]["bundle_id"])
        self.assertEqual(new["customization"], old["customization"])
        files = native_customization._owned_files(new)
        for name in json.loads(original_files["bundle.json"])["config_files"]:
            self.assertEqual(files[name], original_files[name])
        # Studio and the CLI edit the same recipe with every current setting present.
        recipe = native_customization.portable_recipe(self.root, new["bundle_id"])
        self.assertEqual(recipe["document"]["actions"]["open"]["landing"], 0)
        edit = native_customization.configure_plan(self.root, new["bundle_id"], recipe["document"])
        self.apply(edit)
        native_session.inspect_bundle(self.root, edit["selection"]["bundle_id"])
        self.apply(native_session.rollback_plan(self.root))

    def test_shared_settings_saved_by_an_older_release_survive_the_update(self):
        config = self.fixture.fixture.config
        stock = config.parent / "stock-niri"
        stock.write_bytes(b"synthetic stock validator, never run")
        stock.chmod(0o755)
        with self.older_release():
            plan = native_customization.configure_plan(self.root, self.original, OLDER_RECIPE)
            self.apply(plan)
            shared = native_shared.share_plan(
                self.root, plan["selection"]["bundle_id"], config, stock_binary=stock
            )
            self.apply(shared)
        old = native_session.inspect_bundle(self.root, shared["selection"]["bundle_id"])
        self.assertEqual(old["shared"]["document"], OLDER_RECIPE)
        assets, source_bytes = native_shared._assets(old), config.read_bytes()
        self.newer_candidate()
        upgrade = upgrade_plan(self.root, self.candidate)
        self.apply(upgrade)
        new = native_session.inspect_bundle(self.root, upgrade["selection"]["bundle_id"])
        self.assertEqual(new["shared"]["document"], OLDER_RECIPE)
        self.assertEqual(new["customization"], old["customization"])
        self.assertEqual(native_shared._assets(new)["native"], assets["native"])
        self.assertEqual(native_shared._assets(new)["stock"], assets["stock"])
        self.assertEqual(config.read_bytes(), source_bytes)

    def test_only_later_settings_at_their_defaults_may_be_missing(self):
        # A new Effect setting must be listed in LATER_SETTINGS, or this fails.
        name, _, effect = parse_document(OLDER_RECIPE)
        current = effect_document(name, effect)
        self.assertTrue(retained_document_matches(OLDER_RECIPE, current))
        self.assertEqual(
            set(current["actions"]["open"]) - set(OLDER_RECIPE["actions"]["open"]), LATER_SETTINGS
        )
        self.assertTrue(retained_document_matches(current, current))
        changed = deepcopy(current)
        changed["actions"]["open"]["landing"] = 0.5
        self.assertFalse(retained_document_matches(OLDER_RECIPE, changed))
        missing = deepcopy(OLDER_RECIPE)
        del missing["actions"]["open"]["slice_count"]
        self.assertFalse(retained_document_matches(missing, current))
        extra = deepcopy(OLDER_RECIPE)
        extra["actions"]["open"]["unknown"] = 1
        self.assertFalse(retained_document_matches(extra, current))

    def test_candidate_drift_after_review_refuses_without_selecting(self):
        self.newer_candidate()
        plan = upgrade_plan(self.root, self.candidate)
        self.fixture.fixture.binary.write_bytes(b"changed after review")
        with self.assertRaises((ValueError, RuntimeError)):
            self.apply(plan)
        self.assertEqual(native_session.load_selection(self.root)["selected"], self.original)

    def test_failed_validation_restores_selection_and_retains_original_bytes(self):
        old = native_session.inspect_bundle(self.root, self.original)
        self.newer_candidate()
        plan = upgrade_plan(self.root, self.candidate)
        self.fixture.validator.side_effect = ValueError("synthetic validation failure")
        with self.assertRaisesRegex(ValueError, "synthetic validation failure"):
            self.apply(plan)
        self.assertEqual(native_session.load_selection(self.root)["selected"], self.original)
        self.assertEqual(
            native_session.inspect_bundle(self.root, self.original)["binary_sha256"],
            old["binary_sha256"],
        )
        self.fixture.validator.side_effect = None
        self.apply(upgrade_plan(self.root, self.candidate))
        self.assertEqual(
            native_session.load_selection(self.root)["selected"], plan["selection"]["bundle_id"]
        )


if __name__ == "__main__":
    unittest.main()
