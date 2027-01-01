# Niri patches

These four patches turn Niri `916ab0abcf2f5cb1021fd9c8e10689c01908aa54` (26.12) into the
NiriFX session. They are not part of upstream Niri. To install the session, follow the
[session guide](../docs/session.md). [Compositor patches](../docs/development/compositor.md)
explains what each one does, how it behaves and its limits.

The patches are **GPL-3.0-or-later**, like Niri. See [COPYING-NIRI](COPYING-NIRI).

## Build

You need Rust and
[Niri's build dependencies](https://niri-wm.github.io/niri/Getting-Started.html#building).
Builds were last checked with Rust 1.99.0.

| Command | Result |
| --- | --- |
| `python3 scripts/build-nirifx-session.py` | The complete session, optimized and tested |
| `python3 scripts/build-niri-movement.py --release --test` | Only the movement patch |
| The same with `--pointer-wobble` | Movement and pointer wobble |
| The same with `--fragment-drag` | Movement, pointer wobble and continuous fragments |

Partial builds are for finding regressions. Add `--desktop` to include D-Bus, portals and
PipeWire. The scripts fetch the exact commit and check that the patches apply cleanly.

## Isolated build candidates

Every build gets a new folder in `artifacts/native-builds/` with its own source, logs,
`bin/niri` and `manifest.json`. Older builds are never changed, and a failed build stays there
for inspection. Cargo's own files move on to the next build through
`artifacts/native-build-cache/`, which starts over above 10 GB. Nothing is selected for you: name the build in the terminal you test from.

| Build | Variable |
| --- | --- |
| Movement | `NIRIFX_MOVEMENT_MANIFEST` |
| Pointer wobble | `NIRIFX_POINTER_MANIFEST` |
| Continuous fragments, or the complete session | `NIRIFX_FRAGMENT_MANIFEST` |
| Unmodified Niri | `NIRIFX_BASELINE_MANIFEST` |

A tool refuses a build that is damaged, is the wrong kind or was made from other patches. To
check one without running it:

```sh
python3 scripts/inspect-native-build.py --desktop \
  --manifest /path/to/candidate/manifest.json --source /path/to/candidate/source
```

A match means that the files and recorded inputs agree. It is not a signature, and it does not
show that the build works on your desktop.

## Try it in a window

```sh
export NIRIFX_MOVEMENT_MANIFEST=/path/to/candidate/manifest.json
python3 scripts/nested-demo.py --preset vortex --duration-ms 1200
```

This opens a separate Niri with two sample windows and its own config. It needs Quickshell
and a running Niri. On another Wayland desktop, put
`python3 scripts/run-nested.py --window --` in front.

| Key | Action |
| --- | --- |
| Alt+Left, Alt+Right | Swap the two windows |
| Alt+R | Change the column width; start with `--resize` for an effect |
| Alt+Q | Close the demo |

`--pointer-wobble gentle` tries dragging with a pointer build. `--custom FILE` uses your own
look. For continuous fragments, run `python3 scripts/fragment-demo.py` instead: Alt+1, 2 and 3
choose Gentle, Tear and Cascade, and Alt+0 turns them off.
