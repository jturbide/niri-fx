# Shells

Niri draws the window effects, so they work with any shell or bar. The only question is
which program writes your Niri animation settings. Use one at a time: the last `include`
in your Niri config wins, so a NiriFX file can hide a choice made in your shell.

| You use | Open Studio with |
| --- | --- |
| Plain Niri, Waybar or another bar | `niri-fx studio` |
| [iNiR or iRiS](#inir-and-iris) | `niri-fx studio` |
| [DankMaterialShell](#dankmaterialshell) | `niri-fx studio --target standalone` |
| [Noctalia](#noctalia) | `niri-fx studio --target noctalia` with two paths |
| [Your own shell](#your-own-shell) | `niri-fx studio --target standalone`, or an embedded picker |
| [A generated config](#generated-configs), such as Nix or dotfiles | Export a file instead |

Shells apply open, close and resize effects. Move, swap and drag also need the
[NiriFX session](session.md), which works with all of them.

## iNiR and iRiS

Studio detects iNiR and applies looks through iNiR's own helper, so the shell knows about
the change. Press **Apply look** and **Undo last apply** as usual. To choose it yourself:

```sh
niri-fx studio --target inir --active
```

If Studio does not recognize your current animation settings, tell it which iNiR style to
start from, for example `--base bouncy`.

You can also list every NiriFX look in **iRiS Settings → Windows → Movement → Style**:

```sh
niri-fx register
```

Run it again after an update to refresh the list. To remove them, first select another
style in iRiS, then run `niri-fx unregister`. The thumbnails there show timing only, not
the actual effect.

An old version of NiriFX added a button inside iNiR's own files, which could block iNiR
updates. From a source checkout, `python3 scripts/install-iris-integration.py --remove`
shows how it would be removed, and adding `--apply` removes it.

## DankMaterialShell

Studio works without a plugin. The optional launcher plugin lets you search and apply
looks by typing `fx` in the launcher:

![Searching, applying and undoing a look in the launcher](gifs/workflow-dms.gif)

```sh
mkdir -p ~/.config/DankMaterialShell/plugins
cp -r integrations/dms/niriFX ~/.config/DankMaterialShell/plugins/
```

Run this from a source checkout, then enable **NiriFX** in **DMS Settings → Plugins**.
Selecting a look applies it, and **Undo last NiriFX change** goes back. Undo in the
launcher and undo in Studio are separate. Tested with DMS 1.6.2.

## Noctalia

NiriFX works with Noctalia 5 and its **Niri Animations** plugin, which reads presets from
a folder.

![Choosing a NiriFX preset in Noctalia](gifs/workflow-noctalia.gif)

1. Create the folder of presets:

   ```sh
   niri-fx export-pack --output ~/.config/niri/nirifx-presets --apply
   ```

2. Install **Niri Animations** in Noctalia and set:

   | Setting | Value |
   | --- | --- |
   | `presets_dir` | `~/.config/niri/nirifx-presets` |
   | `include_prefix` | `./nirifx-presets` |
   | `target_file` | `~/.config/niri/animations.kdl` |

3. Choose a NiriFX preset in the plugin so it creates that last file.
4. Add `include "animations.kdl"` to the end of your Niri config, then run
   `niri validate`.

You can now choose presets in Noctalia, or connect Studio to the same files:

```sh
niri-fx studio --target noctalia \
  --preset-dir ~/.config/niri/nirifx-presets \
  --picker-file ~/.config/niri/animations.kdl
```

Run the first command again after an update. Files you add to the folder yourself are
kept, as long as their names do not start with `nirifx-`. A shortcut for the Control
Center is in `integrations/noctalia/niriFX`. Tested with Noctalia 5.2.1 and 5.8.0. For
Noctalia 4, use `--target standalone`.

## Your own shell

Two small pickers can run in their own window or inside your settings page:

| Picker | Command | Needs |
| --- | --- | --- |
| Quickshell | `niri-fx picker` | Quickshell |
| GTK 4 | `niri-fx picker --toolkit gtk` | GJS and GTK 4.10 or newer |

![Searching and applying a look in the Quickshell picker](gifs/workflow-quickshell-picker.gif)

To embed one, see the
[shell integration notes](development/shell-integration.md). To open Studio with a key,
add this to the `binds` block of your Niri config:

```kdl
Mod+Shift+F { spawn "niri-fx" "studio"; }
```

## Generated configs

If another tool writes your Niri config, let that tool own the NiriFX file too. Export a
look and include the result after your other animation settings:

```sh
niri-fx render --profile fragment-flow > nirifx-animations.kdl
niri validate -c nirifx-animations.kdl
```

Studio's **Export stock Niri config** gives you the same kind of file. Undo in NiriFX
cannot revert files you manage yourself.
