# Getting started

This guide adds open, close and resize effects to your normal Niri. For move, swap
and drag effects, do this first, then read [The NiriFX session](session.md).

You need:

- Linux with [Niri](https://github.com/niri-wm/niri) and its animations enabled.
  Tested with Niri 26.04 and 26.12.
- A browser with WebGL. Studio opens as an app window in Chromium, or as a tab in
  your default browser.
- Python 3.10 or newer. There are no other dependencies.

## Install

Installing never changes your desktop. Nothing happens until you press Apply.

### Arch Linux and CachyOS

| Package | Effects | Build |
| --- | --- | --- |
| [`niri-fx-lite`](https://aur.archlinux.org/packages/niri-fx-lite) | Open, close, resize | Quick |
| [`niri-fx`](https://aur.archlinux.org/packages/niri-fx) | Also move, swap, drag | Compiles a modified Niri |
| [`niri-fx-git`](https://aur.archlinux.org/packages/niri-fx-git) | Same as `niri-fx`, from the current `main` branch | Compiles a modified Niri |

```sh
paru -S niri-fx-lite
niri-fx studio
```

Install one of them; they replace each other. You can switch later, and your saved
looks and undo history stay in your home directory. **NiriFX Studio** also appears
in your application launcher.

### From source

```sh
git clone --depth 1 https://github.com/jturbide/niri-fx.git
cd niri-fx
python3 -m niri_fx studio
```

Wherever these guides say `niri-fx`, type `python3 -m niri_fx` from this folder. To
add Studio to your application launcher, run `python3 scripts/install-desktop.py`.

### From a release file

Download the `.whl` file and `SHA256SUMS` from the
[latest release](https://github.com/jturbide/niri-fx/releases), then run this in the
same folder:

```sh
sha256sum --ignore-missing -c SHA256SUMS
python3 -m venv ~/.local/share/niri-fx/venv
~/.local/share/niri-fx/venv/bin/pip install --no-index --no-deps ./niri_fx-*.whl
~/.local/share/niri-fx/venv/bin/niri-fx studio
```

Continue only if the first command prints `OK`.

## Apply your first look

1. Studio opens on **Looks**. Choose one, such as **Fragment Flow**. For something
   quieter try **Snappy** or **Soft Landing**; for something louder, **Breaking Glass**.
2. The preview plays by itself. **Replay look** plays it again.
3. Read the short summary next to **Apply look**, then press the button.
4. Open and close a window.

Niri reloads its config on its own, so the effect works immediately. Studio adds one
file, `nirifx/animations.kdl`, next to your Niri config, and one `include` line at
the end of that config.

## iNiR and iRiS

Studio detects iNiR and applies looks through it. See
[Shells](shells.md#inir-and-iris) for this and for other shells.

## Undo

Press **Undo last apply** in Studio. It restores the exact files from before, even
after you close and reopen Studio, and each press goes back one more step. If you
edited those files since, it stops and tells you instead of overwriting your changes.

From a terminal, `niri-fx restore` shows what would be undone for changes made with
`niri-fx setup`, and `niri-fx restore --apply` does it. Studio and the terminal keep
separate histories.

## Update

- **Arch:** update as usual. For `niri-fx-git`, use `paru -Syu --devel`.
- **Source:** run `git pull`.
- **Release file:** install the new file into the same environment with
  `pip install --no-index --no-deps --upgrade`.

Then close and reopen Studio. An update never changes the effects you already
applied; choose a look and apply it again to get its newest version. If you use the
NiriFX session, also follow [its update steps](session.md#update).

Worth knowing when you come from an older version:

| Coming from | What changed |
| --- | --- |
| 0.24 or older | Thirteen presets move differently. Set **Soft landing** and **Depth and shadow** to 0 for the earlier motion. Looks saved by 0.25 or 0.26 do not open in older versions. |
| 0.23 or older | **Combos** became **Looks**, and **Review & apply** became **Apply look**. |
| 0.22 or older | The NiriFX session moved from Niri 26.04 to 26.12 and needs an [update](session.md#update). |
| 0.20 or older | Read the [older upgrade notes](https://github.com/jturbide/niri-fx/blob/v0.25.1/docs/upgrading.md). |

## Uninstall

1. Press **Undo last apply** until your original config is back. If you use the
   NiriFX session, log in to normal Niri.
2. Remove the package with `sudo pacman -R niri-fx-lite` (or the one you installed),
   or delete the folder you installed from.

Saved looks and undo history stay in `~/.local/state/niri-fx`, and session files in
`~/.local/share/niri-fx`. Delete both if you no longer want them.
