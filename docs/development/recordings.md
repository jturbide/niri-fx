# Recordings

The GIFs in [`docs/gifs`](../gifs) are made by scripts from synthetic windows. No real
desktop or application is recorded. The gallery page, its posters and downloads, the
[preset list](../presets.md) and the [settings reference](../settings.md) are generated.

```sh
python3 scripts/build-gallery.py          # needs Pillow
python3 scripts/build-gallery.py --check
python3 scripts/build-readme-previews.py  # needs FFmpeg
python3 scripts/check-docs.py
```

The last grid in the README uses small copies in `docs/gifs/small`. The preview script makes
them for every small GIF the README names; run it after changing that grid or recording one
of its clips again.

## Which script makes what

| Files | Script | Content |
| --- | --- | --- |
| `preset-*`, `compare-*`, `recipe-*`, `*-resize` | `render-readme-gifs.mjs` | The real shaders in a browser, 20 fps |
| Most `profile-*` | `record-combo-showcases.mjs` | Studio playing a look |
| `workflow-*` | `record-studio-workflow.mjs`, `record-library-workflow.mjs`, `record-action-choices.mjs`, `record-portable-recipe.mjs` | Studio in use |
| `pointer-preview-*`, `fragment-preview-*` | `record-pointer-preview.mjs`, `record-fragment-preview.mjs` | Studio's drag previews |
| `workflow-terminal` | `test-terminal.py --record` | The guided menu |
| Picker and shell workflows | `test-quickshell-picker.py`, `test-gtk-picker.py`, `test-shell-workflows.py`, with `--record` | Real pickers in nested Niri |
| `stock-*` | `test-stock-scenarios.py --record`, `record-desktop-motion.py` | Stock Niri, nested |
| `native-swap-*`, `native-*-motion` | `record-native-gif.py` | NiriFX session, nested, 50 fps |
| `native-compiz-*` | `record-classic-looks.py` | NiriFX session, nested: open, swap, drag, maximize and close |
| `native-interrupted` and similar | `record-movement-scenarios.py` | Overlapping actions |
| `native-resize-*-comparison` | `record-resize-*.py` | Old and new build side by side |
| `move-concept`, `swap-concept` | `render-readme-gifs.mjs` | Drawings, not real effects. Label them as concepts |

Examples:

```sh
node scripts/render-readme-gifs.mjs --only=preset-pixel-wipe,compare-pixel-modes
node scripts/record-combo-showcases.mjs --only=fragment-flow
python3 scripts/record-native-gif.py --preset bubble-burst --name native-swap-bubble-burst
```

Browser scripts need Node 22, Chromium and FFmpeg. Nested ones run inside Niri and also need
`wf-recorder`, `grim`, `wtype` and Quickshell. Native ones need a selected
[session build](compositor.md#build-and-test). The comparison scripts also need the older
build and its manifest; run them with `--help`. Raw videos and frames stay in `artifacts/`
until you [clean up](../../CONTRIBUTING.md#clean-up).

## Rules

- **Every preset and look needs its own recording**, at its real timing.
- **Three manifests record how each GIF was made**: `manifest.json`,
  `native-manifest.json` and `scenario-manifest.json`. They hold parameters, file sizes and
  hashes of the sources. `check-docs.py` fails if a preset or a source changed after its
  recording. Record again; do not edit the manifest. With `--allow-stale-recordings`, which
  ordinary pull requests use, a changed source is only listed. A pull request that changes
  the version number must be fully up to date.
- **A shader edit that keeps the same picture does not need new clips.** Run
  `node scripts/prove-identical-output.mjs CHECKOUT` with a checkout of the recorded
  version. It draws every changed shader with both versions, fails on a visible difference
  and records the hashes in `identical-output.json`. `workflow-*` clips show Studio itself
  and need a new recording, unless only link addresses in `preview.html` changed. The
  script checks that too.
- **Do not edit sources while recording.** The Studio recorders notice and discard the take.
- **Record one nested session at a time** and keep its window visible. A hidden window gets
  fewer frames.
- **Say which Niri a clip shows** if it is not the current one. Clips made before the session
  moved to 26.12 need the words "recorded on Niri 26.04" on every page that shows them.
- **Look at the frames** for private text before you commit. Do not publish an uncropped
  shell recording, because its bar can show real system information.
- GIFs show how an effect looks. They do not measure its speed.
