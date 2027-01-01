# Compositor patches

The NiriFX session is Niri `916ab0abcf2f5cb1021fd9c8e10689c01908aa54` (26.12) with four
patches from [`experimental/`](../../experimental/README.md), applied in this order:

| Patch | Adds |
| --- | --- |
| `niri-movement.patch` | A shader for moving windows, and smooth handoffs when moves, resizes and closes overlap |
| `niri-pointer-wobble.patch` | Whole-window bending while dragging, as one piece or as a sheet |
| `niri-fragment-drag.patch` | Pieces that trail the window while dragging |
| `niri-swap.patch` | A separate shader for `swap-window-left` and `swap-window-right` |

They are always shipped together. Builds with fewer patches exist only to find regressions.
The patches and the browser previews derived from them are GPL-3.0-or-later.

## Build and test

```sh
python3 scripts/build-nirifx-session.py
```

This fetches the pinned commit, applies the patches, runs Niri's tests and makes an
optimized build. This command and all builds in the native CI matrix use `--test`.
With that flag, the builder runs the final binary with
`validate -c resources/default-config.kdl` in the pinned checkout. If validation fails,
the builder keeps the log and skips `manifest.json`.

Each run creates a new folder under `artifacts/` and never replaces an earlier build or
installs anything. Pass the printed manifest path to the test tools.

```sh
export NIRIFX_FRAGMENT_MANIFEST=/path/to/candidate/manifest.json
python3 scripts/fragment-demo.py          # try dragging by hand
python3 scripts/nested-demo.py --preset vortex
python3 scripts/test-fragment-drag.py
python3 scripts/test-native-swap.py
```

The tests open their own nested Niri with synthetic windows and never touch your session.
They expect to run inside Niri. Elsewhere, prefix them with
`python3 scripts/run-nested.py --`. The [experimental guide](../../experimental/README.md)
covers single-patch builds, the other manifest variables and build inspection.

`python3 scripts/check-native-compatibility.py matrix` lists the pinned targets, and
`patches` checks that every patch applies. CI builds the complete stack on Ubuntu 24.04
with Rust 1.99.0. That proves it compiles and passes unit tests, not that a desktop works.

## Configuration

```kdl
animations {
    window-movement {
        custom-shader r"..."
        pointer-wobble { strength 0.7; damping 65; frequency 8; }
        fragment-motion { batches 64; delay-far-ms 360; }
    }
    window-swap { custom-shader r"..."; }
}
```

Normal Niri rejects these nodes, so stock exports always leave them out. The
[settings reference](../settings.md) lists the values. A generated movement shader calls
`vec4 move_color(vec3 coords_geo, vec3 size_geo)` and can read `niri_move_delta` and
`niri_move_impulse`.

Two private requests, `niri msg -j niri-fx-capabilities` and
`niri msg -j niri-fx-frame-timings`, report what the running renderer supports. NiriFX
compares the running executable and this report before it enables a native effect. A version
number or a config that parses is never taken as proof.

`pointer-wobble` leans the window with one spring. Adding `sheet` uses 16 masses linked by
springs in a grid instead, drawn as a curved surface, so the window ripples. `frequency` and
`damping` then set each link. The simulation runs in fixed 1/240 s steps, and the bend
grows with the speed of the drag, up to nine tenths of the window's short side. The private pointer report returns `pointer_wobble` 3 when
the renderer has the sheet, and 2 without it; NiriFX accepts both but refuses to
activate `sheet` without 3.

A resize shader that contains the line `// nirifx-resize-sheet: 1` bends the same sheet when
`sheet` is set. The corners are then tied to the corners of the tile and every other mass
stays behind as the tile grows, five times as far as it really moved. NiriFX writes the line
for an Elastic resize with cloth dragging. Older sessions and normal Niri read it as a comment.
A held window ignores it, and continuous fragments take priority.

## How overlapping animations behave

- **Move again or reverse:** the deformation, random seed and speed carry over. Pieces do
  not jump or start a new random layout.
- **Close while opening or moving:** the running effect continues while the window fades.
  This wins over the selected closing effect.
- **Resize again:** width and height keep their own speed and timing. Neighbors follow the
  same path, so no gap opens between them. A generated NiriFX resize shader also keeps its
  pieces.
- **Close while resizing:** the resize effect continues while the window fades. Fullscreen,
  a changed output scale or a failed capture falls back to Niri's normal closing.
- **Config reload:** the running animation finishes with its old settings, and the next one
  uses the new ones. **Off** applies at once.

Speed is continuous across these handoffs, but acceleration is not.

## Dragging

**Pointer wobble** is one spring per window. The bend is limited to 64 logical pixels or
12% of the shorter edge, and settles within two seconds of release.

**Continuous fragments** keep one motion state per piece, up to 4096 pieces. Each piece
follows the window's past positions after its own delay, and the piece under the pointer
stays with it. They need square pieces with no grid rotation, rounding, shrink, size or
direction variation, or waves, a **Together** release and a **Random** or **None** rotation.
Anything else uses the timed movement shader. Settings are fixed during a drag and until it
settles. With this effect, a tiled window detaches after Niri's 8-pixel drag threshold
instead of its usual 256 pixels.

Neither changes where a window is placed or where it receives input.

## Capture and privacy

Effects draw the window into textures of their own. Each capture target (output, screen
capture, screencast) keeps a separate one, so a window hidden from capture must not leak
through an animation. `test-pointer-hardening.py`, `test-fragment-privacy.py`,
`test-resize-material.py` and `test-resize-close.py` check this in nested sessions.

## Known limits

- Windows are still drawn one after another. Pieces from two windows never mix.
- Pieces can be cut off at the edge of an output or workspace.
- Workspace, camera and overview animations have no shader.
- One nested capture test, `test-pointer-hardening.py --output-targets`, fails because the
  parent compositor keeps an old image. Unmodified Niri fails it too.
- Several monitors, screen sharing over PipeWire, suspend and a graphics reset are
  [not tested on real hardware](validation.md#not-tested-yet).
