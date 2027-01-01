# Validation

What has been checked for the current version, and what has not. Detailed records for each
release are in the
[0.25.1 validation page](https://github.com/jturbide/niri-fx/blob/v0.25.1/docs/validation.md).

## Tested

| Area | How | Result |
| --- | --- | --- |
| Every preset and look | GLSL compilation, plus rendered start, middle and end frames in a software browser | Intact when open, empty when closed, no leftover pixels |
| Python and browser exports | The same test documents through both | Same values and shaders |
| Light and material presets, and the 13 refined ones | Opened and closed in nested stock Niri 26.04 and 26.12, with dark, light and see-through windows | Clean, no shader errors |
| Presets added in 0.26 | Opened and closed in nested Niri 26.12, mostly in dark windows; some also in light, see-through, small and large ones | Clean, no shader errors |
| Presets added in 0.28 | Opened and closed in nested stock Niri 26.04 with dark windows | Clean, no shader errors |
| Wobbly Windows and the classic looks | Drags, swaps and moves in the nested session; native and browser motion compared point by point | Same motion; the window stays whole in violent shakes |
| Drawing detail: Lighter | Three presets in nested Niri 26.12; same shaders from Python and the browser | Clean, no shader errors |
| Looks added in 0.24 | Same, on 26.04 | Clean, no shader errors |
| Apply, undo and conflicts | Temporary configs through the real app and command line, including iNiR's helper | Exact original files restored, later edits never overwritten |
| Arch packages | Built, installed, updated and removed in clean Arch containers with two test users | Settings and normal Niri unchanged |
| NiriFX session on Niri 26.12 | Four-patch build, 433 Niri library tests, nested checks on an RTX 4070 Ti | Pass, with the notes below |
| Shell integrations | Real pickers in isolated hosts, with the [listed versions](../troubleshooting.md#tested-versions) | Select, apply and undo work |

One nested check exceeds its time limit on that machine. `test-fragment-concurrency.py`
allows 80 ms for a batch that took 90 ms on both 26.04 and 26.12. Its other assertions pass.
`test-fragment-drag.py` used to report 170 to 193 ms for a reversal: it counted two
screenshots, and each one waits for whole frames while a nested window redraws, with
unmodified Niri too. It now times the pointer moves, which reach the next frame within
6 ms there. Nested Niri also stopped answering for about ten seconds now
and then on both versions, for an unknown reason.

## Not tested yet

- The NiriFX session as a real login, on any hardware.
- Several monitors with different scales or refresh rates, and unplugging one.
- Screen sharing through PipeWire, with popups and blurred backgrounds.
- Suspend and resume, a graphics reset, and unplugging a pointer during a drag.
- Real frame timing on a monitor, and input delay.
- Complete iRiS, DMS or Noctalia desktop sessions.

Someone who runs the session daily can help with the
[checklist](../session.md#check-it-before-daily-use).

## Run the checks

[Contributing](../../CONTRIBUTING.md#checks) lists the standard commands. More focused ones:

| Command | Checks |
| --- | --- |
| `node scripts/test-first-use.mjs` | Choosing, applying and undoing a look with a new account |
| `python3 scripts/studio-e2e.py` | Studio rendering and saving for every family |
| `python3 scripts/test-stock-scenarios.py` | Stock effects in nested Niri |
| `python3 scripts/test-interruptions.py` | Overlapping actions; add `--experimental` for the session |
| `python3 scripts/test-pointer-integration.py` | Apply and undo for drag effects against a nested session |
| `python3 scripts/test-pointer-hardening.py` | Capture privacy, client exit and device removal |
| `python3 scripts/test-resize-material.py --suite all` | Resizes that overlap |
| `python3 scripts/test-resize-close.py --suite all` | Closing during a resize |

Reports go to `artifacts/`. The published ones are in
[`docs/benchmarks`](../benchmarks). When you report a result, say which kind it is: an
automated check, a nested session or a real desktop.
