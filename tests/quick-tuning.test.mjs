// The simple sliders and Surprise me must only ever produce valid, supported looks.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { runInNewContext } from "node:vm";
import { projectRoot } from "../scripts/lib/browser.mjs";

const catalog = JSON.parse(
  execFileSync(
    "python3",
    [
      "-c",
      "import json;from niri_fx.preview import preview_catalog;from niri_fx.model import Effect;print(json.dumps(preview_catalog(Effect())))",
    ],
    { cwd: projectRoot, encoding: "utf8", maxBuffer: 16 * 1024 * 1024 },
  ),
);
const load = (file, call) =>
  runInNewContext(
    readFileSync(new URL("../niri_fx/" + file, import.meta.url), "utf8") + "\n" + call,
    { catalog, structuredClone, TextEncoder, TextDecoder, btoa, atob },
  );
const quick = load("quick-tuning.js", "createQuickTuning(catalog)");
const core = load("effect-core.js", "createEffectCore(catalog)");
const plain = (value) => JSON.parse(JSON.stringify(value));
const document = (actions) => ({ kind: "profile", schema: 3, name: "Quick look", actions });
const empty = { open: null, close: null, resize: null, movement: null, swap: null };
const styles = (open, close) => ({
  ...empty,
  open: { ...catalog.presets[open], resize: false },
  close: { ...catalog.presets[close], resize: false },
});
function generator(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let value = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    value = (value + Math.imul(value ^ (value >>> 7), 61 | value)) ^ value;
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

test("every built-in style stays valid at both ends of each slider", () => {
  for (const id of Object.keys(catalog.presets)) {
    const actions = styles(id, id);
    for (const changed of [
      quick.setIntensity(actions, 0),
      quick.setIntensity(actions, 1),
      quick.setDuration(actions, 1),
      quick.setDuration(actions, 9999),
      quick.setHue(actions, 0),
      quick.setHue(actions, 360),
    ])
      assert.doesNotThrow(() => core.normalizePreset(document(plain(changed))), id);
    assert.deepEqual(
      plain(quick.setIntensity(actions, quick.read(actions).intensity?.value ?? 0.5)),
      plain(actions),
      id + " must not change until its slider moves",
    );
  }
});

test("sliders move both actions together and read back their position", () => {
  const actions = styles("burn-away", "momentum-glide");
  for (const value of [0.1, 0.5, 0.9])
    assert.ok(
      Math.abs(quick.read(quick.setIntensity(actions, value)).intensity.value - value) < 1e-3,
    );
  const faster = quick.setDuration(actions, 650);
  assert.equal(faster.open.open_ms, 650);
  assert.equal(faster.close.close_ms, Math.round((actions.close.close_ms * 650) / 1300));
  assert.equal(quick.read(actions).color.actions.join(), "open");
  assert.equal(quick.setHue(actions, 200).close.edge_hue, actions.close.edge_hue);
});

test("vortex intensity keeps its turning direction", () => {
  const actions = styles("soft-swirl", "soft-swirl");
  assert.ok(actions.open.distortion_twist < 0);
  assert.ok(quick.setIntensity(actions, 1).open.distortion_twist < actions.open.distortion_twist);
});

test("controls are absent for styles and actions that cannot use them", () => {
  const plainReveal = quick.read(styles("iris-bloom", "iris-bloom"));
  assert.equal(plainReveal.intensity, null);
  assert.equal(plainReveal.color, null);
  const inactive = quick.read({ ...empty, close: "off" });
  assert.deepEqual(plain(inactive), { speed: null, intensity: null, color: null });
});

test("a neutral glow shows the chosen color", () => {
  const actions = styles("ember-erosion", "ember-erosion");
  assert.equal(quick.read(actions).color.neutral, true);
  const blue = quick.setHue(actions, 210);
  assert.equal(quick.read(blue).color.neutral, false);
  assert.equal(quick.read(blue).color.hue, 210);
});

test("Surprise me pairs only one mood, stays valid and keeps other actions", () => {
  const random = generator(7),
    seen = new Set();
  let actions = {
    ...styles("balanced", "implosion"),
    resize: { ...catalog.presets.balanced, resize: false },
    movement: "off",
  };
  const kept = plain({ resize: actions.resize, movement: actions.movement, swap: actions.swap });
  for (let index = 0; index < 1500; index++) {
    const result = quick.surprise(actions, random),
      mood = catalog.quick_tuning.moods[result.mood];
    assert.ok(mood.open.includes(result.open) && mood.close.includes(result.close));
    const next = plain(result.actions);
    core.normalizePreset(document(next));
    assert.deepEqual({ resize: next.resize, movement: next.movement, swap: next.swap }, kept);
    const colored = quick.read(next).color?.actions.map((action) => next[action].edge_hue);
    if (colored && mood.hues.length) {
      assert.equal(new Set(colored).size, 1, "both actions share one glow color");
      assert.ok(mood.hues.some(([low, high]) => colored[0] >= low && colored[0] <= high));
    }
    assert.ok(next.open.open_ms <= mood.duration[1] && next.close.close_ms <= next.open.open_ms);
    assert.ok(
      next.open.family !== actions.open.family || next.close.family !== actions.close.family,
    );
    seen.add(result.open + "/" + result.close);
    actions = next;
  }
  const possible = new Set(
    Object.values(catalog.quick_tuning.moods).flatMap((mood) =>
      mood.open.flatMap((open) => mood.close.map((close) => open + "/" + close)),
    ),
  );
  assert.equal(seen.size, possible.size, "every curated pairing can appear");
});
