# Architecture

NiriFX turns validated settings into Niri config with GLSL shaders. Python does this for the
command line and local Studio. JavaScript does the same in the browser, so that Studio also
works offline. There is no background service.

```mermaid
flowchart LR
    Catalog[Presets and parameters] --> Documents[Documents and profiles]
    Catalog --> Shaders[Shader generation]
    Documents --> Shaders
    Shaders --> Preview[Studio page]
    Documents --> CLI[Command line]
    Shaders --> CLI
    Preview --> Server[Local Studio server]
    CLI --> Setup[Plan, apply, undo]
    Server --> Setup
    Setup --> Storage[Atomic file writes]
```

Arrows mean "supplies data to". The first three boxes never import a shell adapter, the
server or the writer. A test enforces that.

## Modules

| Module in `niri_fx/` | Role |
| --- | --- |
| `parameters.py`, `model.py` | Every option: type, limits, label, families |
| `presets.py`, `catalog.py`, `profiles.py` | Built-in effects, looks and collections |
| `documents.py` | Reading and checking JSON |
| `pointer.py`, `fragment_motion.py`, `motion.py` | Drag effects and workspace timing |
| `effects.py`, `shaders/` | GLSL and Niri config output |
| `preview.py`, `preview.html`, `studio.js`, `studio.css` | The Studio page |
| `effect-core.js` | Validation and shader generation in the browser, without page access |
| `library.js`, `library.py` | Choosing, saving and applying looks |
| `quick_tuning.py`, `quick-tuning.js` | Quick sliders and Surprise me |
| `pointer-preview.js`, `fragment-preview.js`, `motion-preview.js` | Drag previews and labelled concepts |
| `studio.py` | The local server and app window |
| `setup.py`, `pack.py`, `storage.py` | Plans, undo snapshots, preset folders, file writes |
| `integration.py`, `inir_serializer.py` | iNiR's preset registry |
| `picker.py`, `qml/`, `gtk/`, `terminal.py` | Desktop pickers and the guided menu |
| `capabilities.py`, `diagnostics.py` | What the running Niri supports; `doctor` |
| `agent.py`, `agent_data/` | `agent-info` and the bundled skill |
| `native_*.py`, `package_session.py` | Installing, selecting, updating and recovering the NiriFX session |

## Two implementations, one behavior

Python and JavaScript both check documents and build shaders. The parameter list exists only
in Python, and the page receives it as data. Tests compare the output for every preset, and
both read the same [test documents](../../tests/fixtures/documents.json). A format change
needs both sides and those cases updated together.

Numbers are written with six decimals and the same rounding in both languages. Session
settings keep full precision.

## Documents

[JSON files](../command-line.md#json-files) lists the formats.

- An action is an effect, `null` (keep what the config does) or `"off"`.
- Unknown fields and values out of range are errors, never ignored.
- Saved looks store every value, so a later change to a preset does not change them.
- Schema 4 needs all 18 fragment settings. They are kept even when Move is off, and older
  schemas never gain them.
- Stock exports leave out move, swap, pointer and fragment settings, including explicit
  "off" values. Normal Niri would reject them.
- A shader never comes from a document.

## Writing files

`setup` plans first. The plan holds each path, the resolved symlink target and the content
before and after, with a hash of it all. Applying checks that nothing changed since, takes a
snapshot, writes and validates with Niri. A failed write is rolled back.

- Undo compares current content with what NiriFX wrote. If someone edited the file since, it
  stops. A conflict is never permission to overwrite.
- An interrupted apply or undo leaves a marked snapshot that `restore` can finish.
- A missing file and an empty file are different. Undo restores the right one.
- Locks only protect against other NiriFX processes. Each file is replaced atomically, but a
  group of files is not.

Every writer (Studio, pickers, agents, the session) uses this path. Do not add another one.

## NiriFX session storage

Each installed version is a *bundle*: a compositor, its config and a hash of everything,
never edited afterwards. Selecting one changes which bundle the next login starts. The
compositor that is running is never replaced.

With shared settings, the user's normal config stays the source. NiriFX writes two files from
one saved look: one that normal Niri can read, and one for the session. It validates with
both executables. A separate frozen copy stays available for recovery. Niri reloads shared
files by itself and cannot report which revision it loaded, so NiriFX reports "written", not
"active".

Applying to a running session needs a match between the process behind the Niri socket, the
bundle and the renderer's own report. A version number is not enough.

## Studio server

It listens on loopback only, refuses other local users, and requires a per-session token and
matching origin for writes. File paths are fixed at launch, so the page can never choose one.
Documents are limited to 32 KiB. It stops by itself when idle.

## Shader rules

- `coords_geo` is relative to the window. Convert with `size_geo` before you measure angles
  or distances, or wide windows look wrong.
- Return transparent outside the texture. Clamping smears the last pixel.
- Colors are premultiplied by alpha. Fade RGB and alpha together, and multiply added light by
  the sampled alpha.
- The window must be exactly intact at one end and fully transparent at the other. Handle
  both ends explicitly.
- Everything comes from the seed, progress and settings. There is no state between frames.
- For each output pixel, a shader looks for the pieces that could cover it. If you change how
  pieces move, prove that the search area still reaches all of them and write the bound next
  to the loop.
- Keep the math explanation in the GLSL file.

[Compositor patches](compositor.md) covers what the session adds.

## Pickers

The Quickshell, GTK and terminal pickers call the command line and hold no config logic. A new
selection drops the previous review. Only one operation runs at a time, and a window waits
for it before closing. Undo names the transaction it reviewed.
