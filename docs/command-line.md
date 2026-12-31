# Command line

Everything in Studio is also available from a terminal. From a source checkout, type
`python3 -m niri_fx` instead of `niri-fx`.

## Guided menu

Run `niri-fx` with no arguments. Choose a look by name or number, read the list of files
that will change, then type `apply`. Run it again and type `undo` to go back.

![Choosing, applying and undoing a look in the terminal](gifs/workflow-terminal.gif)

## Find a look

```sh
niri-fx list --text --recommended
niri-fx list --profiles --text
niri-fx list --collection shapes --text
niri-fx list --text --search pixel
```

Leave out `--text` to get JSON. A **preset** is one effect; a **profile** is a look with
separate effects for each action. `niri-fx list --collections --text` lists the
collections.

## Apply and undo

Commands that change files show their plan first and only write with `--apply`.

```sh
niri-fx setup --target standalone --profile fragment-flow
niri-fx setup --target standalone --profile fragment-flow --apply
niri-fx restore
niri-fx restore --apply
```

`restore` goes back one step each time. It refuses to overwrite files you edited after
applying. Useful options for `setup`:

| Option | Meaning |
| --- | --- |
| `--preset NAME` | Use one effect for opening and closing |
| `--custom FILE` | Use a look saved as JSON |
| `--config FILE` | Your Niri config, if it is not in the usual place |
| `--no-launcher` | Do not add Studio to the application launcher |
| `--expect-plan HASH` | With `--apply`, stop if anything changed since you saw that plan |

In a script, read `plan_sha256` from the first command and pass it to the second with
`--expect-plan`.

## Make your own look

Start from built-in effects:

```sh
niri-fx profile --name "Quiet exit" \
  --open preserve --close frost-vanish --resize off > quiet-exit.json
niri-fx studio --custom quiet-exit.json
```

Each of `--open`, `--close`, `--resize`, `--movement` and `--swap` takes a preset name,
`preserve` (keep what your config does) or `off`. `--pointer` takes `gentle`,
`rubber-sheet`, `release-settle`, `wobbly-windows`, `preserve` or `off`. `--fragment-preset` takes `gentle`,
`tear` or `cascade`, and `--desktop-motion` takes `gentle`, `balanced` or `playful`.

Or change the options of one effect. The [settings reference](settings.md) lists them all:

```sh
niri-fx render --preset balanced --particles 400 --gravity down > my-effect.kdl
niri-fx render --custom quiet-exit.json > quiet-exit.kdl
niri validate -c quiet-exit.kdl
```

`render` prints Niri config that you can include yourself. `inspect --custom FILE` checks
a JSON file and prints it with every value filled in. The
[examples](../examples/README.md) folder has files to start from.

## JSON files

Looks are plain JSON and contain only settings, never code. Unknown fields and values out
of range are refused.

| Kind | Schema | Contents |
| --- | --- | --- |
| Single effect | 3 | One effect for opening and closing |
| Profile | 2 | `open`, `close`, `resize` and `movement` |
| Profile | 3 | The same plus `swap` |
| Profile | 4 | The same plus `fragment_motion`, the 18 continuous fragment settings |

In a profile, each action is an effect, `null` (preserve) or `"off"`. Profiles can also
hold `pointer` and `motion` (workspace timing). NiriFX chooses the lowest schema that fits,
and still reads profiles with schema 1.

## Check your setup

```sh
niri-fx doctor --text
```

It reports your Niri version, whether the config is valid, and which effects your running
Niri supports. It exits with 0 when all is well, 1 when something is missing and 2 on an
error. Without `--text` it prints JSON.

## NiriFX session commands

`niri-fx native --help` lists them, and [The NiriFX session](session.md) explains when to
use each. They follow the same pattern: run once to review, then again with
`--apply --expect-plan PLAN_SHA256`.

| Command | Use |
| --- | --- |
| `native status` | List installed versions and what they are used for |
| `native adopt` | Set up or update the Arch package's session |
| `native install --candidate DIR` | Install a session you built |
| `native configure ID --profile NAME` | Change effects for the next login; add `--live` to change them now |
| `native export ID` | Print the saved look as JSON |
| `native share ID --config FILE` | Follow your normal Niri settings |
| `native recover ID` | Go back to the saved copy of your settings |
| `native rollback` | Go back to the previous version or effects |
| `native cleanup` | Delete versions nothing uses |

## Where files are kept

| Path | Contents |
| --- | --- |
| `~/.config/niri/nirifx/` | The applied effects |
| `~/.local/state/niri-fx/` | Saved looks and undo history |
| `~/.local/share/niri-fx/` | NiriFX session files |

`XDG_CONFIG_HOME`, `XDG_STATE_HOME` and `XDG_DATA_HOME` are respected. `--state DIR` uses
another folder for history; pass the same value when you undo.
