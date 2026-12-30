# Examples

JSON looks to open, change and share. Opening one does not change your desktop:

```sh
niri-fx studio --custom examples/meteor-shower.json
```

You can also use **Import** in Studio, or pass the file to `render`, `preview` or `setup` with
`--custom`. See the [command line guide](../docs/command-line.md).

**Custom effects**, which are not built in:

| File | What it does |
| --- | --- |
| [meteor-shower](meteor-shower.json) | 1,800 pieces falling and tumbling |
| [orbit-burst](orbit-burst.json) | A burst that sweeps half a turn around the center |
| [reverse-gravity](reverse-gravity.json) | Pieces lifted upward |
| [resize-full](resize-full.json) | Breaks up the whole window on resize |
| [resize-edge](resize-edge.json) | Breaks up only the edges on resize |
| [resize-soft](resize-soft.json) | A light breakup on resize |

**Looks** with separate actions are in [profiles](profiles/README.md).

**Every other file here** is a built-in preset with the same name. Find it in the
[preset list](../docs/presets.md).

**[experimental](experimental)** has Niri config for pointer wobble. Only the
[NiriFX session](../docs/session.md) can read it.
