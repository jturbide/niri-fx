# Shell integration

For people adding NiriFX to a shell. Users should read [Shells](../shells.md).

An integration never renders effects or writes Niri config itself. It calls the
`niri-fx` command, which validates, shows a plan, applies it and keeps an undo history. Pass
arguments as a list, not as a shell string, and use a separate `--state` folder so your undo
history does not mix with others.

```sh
niri-fx list --documents
niri-fx setup --target standalone --profile fragment-flow --no-launcher
niri-fx setup --target standalone --profile fragment-flow --no-launcher \
  --apply --expect-plan PLAN_SHA256
niri-fx restore --state DIR --apply
```

The [DMS plugin](../../integrations/dms/niriFX) is a small example.

## Quickshell picker

`niri-fx picker --qml-dir` prints the folder to import:

```qml
import QtQuick
import Quickshell
import "file:///absolute/path/to/niri_fx/qml" as NiriFX

ShellRoot {
    NiriFX.NiriFXController {
        id: fx
        command: ["/absolute/path/to/niri-fx"]
    }
    FloatingWindow {
        implicitWidth: 980
        implicitHeight: 780
        NiriFX.NiriFXPicker { anchors.fill: parent; controller: fx }
    }
}
```

| Controller member | Use |
| --- | --- |
| `query`, `family`, `items`, `families` | Search and filter |
| `select(id)`, `selectedDocument`, `actions` | Choose an entry and read its actions |
| `loadFile(path)`, `loadUrl(url)` | Load a JSON look |
| `review()`, `reviewPlan` | Ask for a plan without writing |
| `allowResize`, `canApply`, `apply()` | Apply the reviewed plan; a look with resize needs `allowResize` |
| `refreshUndo()`, `undoTransaction`, `undo()` | Undo |
| `openStudio()` | Open the selection in Studio |
| `busy`, `status`, `error`, `undoStatus`, `completed(action, success)` | Progress and results |

`configPath` and `statePath` set other locations.

## GTK 4 picker

`niri-fx picker --gtk-dir` prints the folder. It is a plain GTK 4 widget for GJS, and works
in AGS 3 ([example](../../integrations/ags/app.js)):

```js
const { createPickerWindow, createPicker } = await import(
  "file:///absolute/path/to/niri_fx/gtk/picker.mjs"
);
const picker = createPickerWindow(app, { command: ["/absolute/path/to/niri-fx"] });
picker.window.present();
```

`createPicker(options)` returns a `widget` to place in your own window, with `controller`,
`ready` and `dispose()`. Its controller has the same actions as the Quickshell one, with
`filter(query, family)`, `document`, `consentResize(bool)` and `subscribe(listener)`.
`configPath` and `statePath` are options here too.

For both pickers, do not close, reload or dispose while `busy` is true. That could stop a
write halfway.

## iNiR and iRiS

NiriFX uses iNiR's external preset registry, normally
`~/.config/inir/niri-animation-presets.json`, and its `scripts/niri-config.py` helper. It
does not change iNiR's files.

- Built-in entries start with `niri-fx-`, and saved ones with `niri-fx-custom-`. Other
  entries are never touched. Broken JSON or an ID owned by someone else stops the write.
- An entry copies the other animation timings of the recognized base style. If the active
  style is unknown, the user must pass `--base`.
- **Off** is stored as a zero-duration animation without a shader, which is how iNiR
  represents it. Move, swap and drag settings are left out.
- Registering does not select a style. Applying from Studio does, through iNiR's helper,
  and saves both files for undo.
- Before each apply, NiriFX checks that the helper still has the functions it expects. If
  not, it refuses and explains why.

## Test an integration

```sh
python3 scripts/test-quickshell-picker.py
python3 scripts/test-gtk-picker.py --ags /path/to/ags
python3 scripts/test-shell-workflows.py --help
```

These use temporary configs. The GTK and shell tests need to run inside Niri.
