# Adding an effect

A **preset** is a named set of values for an existing family. Add a new **family** only when
the effect needs a different shader. Read the
[shader rules](architecture.md#shader-rules) first.

## A new preset

1. Add it to [`presets.py`](../../niri_fx/presets.py). Leave resize off.
2. Add `examples/NAME.json` with the same values.
3. Record it and rebuild the gallery:

   ```sh
   node scripts/render-readme-gifs.mjs --only=preset-NAME
   python3 scripts/build-gallery.py
   python3 scripts/check-docs.py
   ```

4. Update the preset count in the README and add a line to the changelog.

A good preset has a clear purpose and looks different from the existing ones at its real
timing.

A new look goes in [`catalog.py`](../../niri_fx/catalog.py), with a JSON file in
`examples/profiles/` and a recording named `profile-NAME`. Add it to
[`showcases.json`](../gifs/showcases.json).

## A new option

Add it with `parameter()` in [`model.py`](../../niri_fx/model.py): label, range or choices,
families, and a GLSL token if the shader uses it. The command line, Studio and
[settings reference](../settings.md) pick it up. `integer=True` limits what users can enter;
`glsl_type="int"` is only for shader code that needs an integer, such as a loop limit. Do not
write a second list of limits anywhere. The default must keep existing looks unchanged.

## A new family

1. Add its capabilities to the family catalog and a GLSL file with the same name in
   `niri_fx/shaders/`. Tokens are written `@NAME@`.
2. Declare resize or movement only if the shader really supports it. Unsupported actions must
   fail, not fall back to another family.
3. Explain the math and the search limits in the GLSL file.
4. Add presets as above, and a row to the [effects guide](../effects.md).

## Test it

Run the [standard checks](../../CONTRIBUTING.md#checks). Add tests for the new behavior: the
option changes the picture, its extremes work, the window is intact and empty at the two
ends, and see-through windows stay see-through. Add cases to the shared test documents for new
validation rules. For changed motion, also try it in nested Niri, and say which version you
used.
