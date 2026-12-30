# Troubleshooting

Start with `niri-fx doctor --text`. It checks Niri, your config and what your setup
supports.

## I applied a look and nothing happens

- Check that animations are on: your Niri config must not contain `animations { off }`.
- Run `niri validate`. Niri ignores a config with errors.
- Look for another animation file included *after* `nirifx/animations.kdl`. The last one
  wins. If your shell manages animations, see [Shells](shells.md).
- If Studio says **next login**, log out and in again.

## Move, swap or drag effects do nothing

Normal Niri cannot animate these. They need the [NiriFX session](session.md). Studio
previews them everywhere, which does not mean they are active.

## Resize does nothing

Built-in looks do not change resize. In Studio, open **Customize** and set **Resize** to
**NiriFX Style**. Dragging a window edge does not play the effect; changing the column
width does.

## The effect stutters

For Fragments and Slices, set **Drawing detail** to **Lighter** under **Advanced controls**.
Otherwise lower **Intensity**, reduce the number of pieces, or choose a lighter look such as Snappy,
Spring Wobble or Pixel Wipe. Glass and dense fragments cost the most. Large and
high-resolution windows cost more than small ones. See
[Performance](effects.md#performance).

## Pieces are cut off at the edge of the screen

Niri only draws inside a limited area around the window. Lower the spread, gravity or
orbit.

## Studio is blank or opens in a tab

- A blank preview means WebGL is not available. Try a current browser with
  `niri-fx studio --browser`.
- The app window needs Chromium. Without it, Studio opens in your default browser.
- If the page says it is disconnected, start Studio again. It stops 15 minutes after its
  window closes.
- After an update, close Studio and open it again. Reloading the page is not enough.

## Undo is refused

You or another program changed the files after applying. NiriFX does not overwrite those
changes. Copy what you want to keep, compare it with the originals in
`~/.local/state/niri-fx`, and fix the file by hand. Do not delete that folder.

If the computer stopped in the middle of an apply, run undo again; it lists what is left.

## `No module named niri_fx` after a Python update (Arch)

Rebuild the package for the new Python version, for example with
`paru -S --rebuild niri-fx-lite`.

## The NiriFX session does not start

Choose **Niri** at the login screen, then open Studio. If a build is missing or damaged,
it offers **Review recovery**. If Niri reports a missing library, finish your system
update and rebuild `niri-fx`. More in [Go back](session.md#go-back).

## Tested versions

| Software | Tested with |
| --- | --- |
| Niri, for open, close and resize | 26.04 and 26.12, in nested windows |
| NiriFX session | Based on Niri 26.12, in nested windows; not as a real login |
| Python | 3.10 to 3.14 |
| iNiR / iRiS | Helper versions `c08bb92` and `db2233c` |
| DankMaterialShell | 1.6.2 |
| Noctalia | 5.2.1 and 5.8.0 with Niri Animations 0.2.0 |
| Quickshell | 0.3.1 |
| GTK picker | GJS 1.88.1, GTK 4.22.5, AGS 3.1.2 |

Other versions may work. The [test notes](development/validation.md) say what was checked.

## Report a problem

[Open an issue](https://github.com/jturbide/niri-fx/issues) with the output of
`niri-fx --version` and `niri --version`, your GPU, your shell and the look you used.
Leave out your full desktop config and any Studio address from your browser, since it
contains a session key. For security problems, follow [SECURITY.md](../SECURITY.md).
