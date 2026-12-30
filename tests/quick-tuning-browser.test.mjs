// Real clicks and slider events: one Undo step each, other choices untouched.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { launchBrowser, projectRoot } from "../scripts/lib/browser.mjs";

test("quick sliders and Surprise me edit the current look with Undo", async (t) => {
  const directory = mkdtempSync(join(tmpdir(), "nirifx-quick-"));
  t.after(() => rmSync(directory, { recursive: true, force: true }));
  const page = join(directory, "studio.html");
  writeFileSync(
    page,
    execFileSync(
      "python3",
      [
        "-c",
        "from niri_fx.preview import preview_document;from niri_fx.catalog import PROFILES;print(preview_document(PROFILES['breaking-glass'],'Breaking Glass'))",
      ],
      { cwd: projectRoot, encoding: "utf8", maxBuffer: 16 * 1024 * 1024 },
    ),
  );
  const browser = await launchBrowser();
  t.after(() => browser.close());
  await browser.navigate(pathToFileURL(page).href, { width: 1280, height: 900 });
  const { evaluate } = browser,
    current = () => evaluate("effectDocument()"),
    move = (control, value) =>
      evaluate(
        `(()=>{const input=byId("quick-${control}");input.value=${value};input.dispatchEvent(new Event("input"));input.dispatchEvent(new Event("change"))})()`,
      ),
    ready = async () => {
      assert.equal(await evaluate("document.documentElement.dataset.shaderStatus"), "ready");
      assert.equal(await evaluate('byId("error").textContent'), "");
    };
  await evaluate('byId("reduced-motion").click()');
  const start = await current();
  assert.equal(await evaluate('byId("quick-undo").disabled'), true);
  await move("color", 120);
  assert.equal((await current()).actions.open.edge_hue, 120);
  assert.equal((await current()).actions.close.edge_hue, 120);
  assert.equal(await evaluate('byId("quick-color").getAttribute("aria-valuetext")'), "Green");
  await move("intensity", 90);
  assert.ok((await current()).actions.open.light_intensity > start.actions.open.light_intensity);
  await move("speed", 100);
  assert.equal((await current()).actions.open.open_ms, 100);
  await ready();
  for (let step = 0; step < 3; step++) await evaluate('byId("quick-undo").click()');
  assert.deepEqual(await current(), start);
  assert.equal(await evaluate("document.activeElement.id"), "replay-look");

  const surprise = 'byId("surprise-look").click()';
  for (let press = 0; press < 12; press++) {
    await evaluate(surprise);
    await ready();
    assert.match(await evaluate('byId("status").textContent'), /opening, .* closing/);
  }
  const { actions } = await current();
  assert.deepEqual(
    { resize: actions.resize, movement: actions.movement },
    { resize: start.actions.resize, movement: start.actions.movement },
  );
  await evaluate('byId("quick-undo").click()');
  assert.doesNotMatch(await evaluate('byId("status").textContent'), /opening, .* closing/);
  await evaluate('document.querySelector("[data-style=spotlight]").click()');
  assert.equal(await evaluate('byId("quick-intensity").disabled'), true);
  assert.equal(await evaluate('byId("quick-color-control").hidden'), true);
});
