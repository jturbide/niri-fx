# NiriFX

![NiriFX: window effects for niri](docs/assets/nirifx-banner.svg)

[![Checks](https://github.com/jturbide/niri-fx/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/jturbide/niri-fx/actions/workflows/checks.yml)
[![Latest release](https://img.shields.io/github/v/release/jturbide/niri-fx?include_prereleases&label=release)](https://github.com/jturbide/niri-fx/releases)
[![License: MIT and GPL-3.0-or-later](https://img.shields.io/badge/license-MIT%20%2B%20GPL--3.0--or--later-blue)](THIRD_PARTY.md)
[![Discussions](https://img.shields.io/github/discussions/jturbide/niri-fx)](https://github.com/jturbide/niri-fx/discussions)
[![Sponsor](https://img.shields.io/badge/Sponsor-jturbide-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/jturbide)

Animated window effects for the [Niri](https://github.com/niri-wm/niri) compositor.
Windows can shatter, burn, freeze, tear, melt or crumble to sand when they open, close and resize.
Pick a look in a small app called Studio, preview it, apply it, and undo it with one
button.

| Breaking Glass | Paper To Ash | Holodeck |
| --- | --- | --- |
| ![A window assembles from glass shards, then shatters](docs/gifs/profile-breaking-glass.gif) | ![A page unrolls into a window, then burns away](docs/gifs/profile-paper-to-ash.gif) | ![A hologram scans a window in and out](docs/gifs/profile-holodeck.gif) |
| **Molten Gold** | **Fragment Flow** | **Event Horizon** |
| ![A window pours in as liquid gold, then melts](docs/gifs/profile-molten-gold.gif) | ![Fragments assemble into a window, then collapse inward](docs/gifs/profile-fragment-flow.gif) | ![A window unwinds from a swirl and is pulled back in](docs/gifs/profile-event-horizon.gif) |

There are **96 presets** and **41 ready-made looks**. See them all in the
[gallery](https://jturbide.github.io/niri-fx/gallery/), or
[try them in your browser](https://jturbide.github.io/niri-fx/studio/) without
installing anything.

## Which one do I need?

| Package | Effects | What it installs |
| --- | --- | --- |
| [`niri-fx-lite`](https://aur.archlinux.org/packages/niri-fx-lite) | Open, close, resize | Studio and the command line. Works with your normal Niri. **Start here.** |
| [`niri-fx`](https://aur.archlinux.org/packages/niri-fx) | Also move, swap and drag | The same tools plus the NiriFX session, a modified Niri you choose at login. Compiles from source. |

The NiriFX session is experimental. It is tested in nested windows, not yet as a
real login. Your normal Niri stays installed either way. See the
[move, swap and drag effects](docs/effects.md#move-and-swap).

## Quick start

You need Niri with animations enabled, and a browser with WebGL.

**Arch Linux and CachyOS**

```sh
paru -S niri-fx-lite
niri-fx studio
```

**Other distributions** (Python 3.10 or newer, no other dependencies)

```sh
git clone --depth 1 https://github.com/jturbide/niri-fx.git
cd niri-fx
python3 -m niri_fx studio
```

Then, in Studio:

1. Choose a look. The preview plays by itself.
2. Press **Apply look**, then open and close a window to see it.
3. Press **Undo last apply** to go back.

Installing changes nothing on your desktop. Applying adds one file,
`nirifx/animations.kdl`, next to your Niri config and one `include` line that loads
it. Undo puts the original files back.

## Configure

- **In Studio:** use the **Intensity**, **Speed** and **Glow color** sliders, or
  open **Customize** to choose a different effect for each action.
- **From a terminal:** run `niri-fx` for a guided menu, or see the
  [command line guide](docs/command-line.md).
- **Every option:** the [settings reference](docs/settings.md).

iNiR, DankMaterialShell and Noctalia manage their own Niri config. Follow
[Shells](docs/shells.md) if you use one of them.

## Documentation

- [Getting started](docs/getting-started.md): install, update, undo, uninstall
- [Studio](docs/studio.md): choose, tune, save and share looks
- [Effects](docs/effects.md): what each effect does and where it works
- [The NiriFX session](docs/session.md): move, swap and drag effects
- [Troubleshooting](docs/troubleshooting.md)

The [documentation index](docs/README.md) lists the rest. To help out, read
[Contributing](CONTRIBUTING.md). Changes are in the [changelog](CHANGELOG.md).

## License

NiriFX is [MIT](LICENSE). The Niri patches used by the NiriFX session are
[GPL-3.0-or-later](experimental/COPYING-NIRI), like Niri itself. See
[third-party notices](THIRD_PARTY.md).

## Star history

<a href="https://star-history.com/#jturbide/niri-fx&Date"><img src="https://api.star-history.com/svg?repos=jturbide/niri-fx&type=Date" alt="NiriFX GitHub star history" width="480"></a>
