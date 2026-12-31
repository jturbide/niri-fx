# Example looks

Each file sets a separate effect for each action. Open one in Studio without changing your
desktop:

```sh
niri-fx studio --custom examples/profiles/edge-ripple-subtle.json
```

Files named after a built-in look, such as `fragment-flow.json`, are that look. See the
[list](../../docs/presets.md#looks). The others:

| Files | What they add | Needs the NiriFX session |
| --- | --- | --- |
| `elastic-resize`, `accordion-resize`, `ripple-resize` | A resize effect from each family | No |
| `edge-ripple-subtle`, `edge-ripple-expressive` | A resize ripple along the moving edges | No |
| `torsion-subtle`, `torsion-expressive` | A resize twist | No |
| `triangle-edge-rebuild`, `hexagon-edge-rebuild`, `circle-soft-reflow` | A resize effect with shaped pieces | No |
| `fragments-motion-resize`, `ribbons-motion-resize`, `elastic-motion-resize` | The matching look, with resize | No |
| `fragments-motion-native`, `ribbons-motion-native`, `elastic-motion-native` | The same, with resize and move | Yes, for move |
| `compiz-classic-native`, `compiz-fire-native`, `compiz-lamp-native`, `compiz-beam-native`, `compiz-show-native`, `compiz-dream-native` | The matching look, with resize, move, swap and drag | Yes, for move, swap and drag |
| `fragment-wake-motion` | Move only | Yes, for move |
| `continuous-gentle`, `continuous-tear`, `continuous-cascade`, `continuous-long-trail` | Pieces that trail while you drag | Yes, for drag |
| `pointer-preview-gentle`, `pointer-preview-rubber-sheet`, `pointer-preview-release-settle`, `pointer-preview-wobbly-windows` | A window that bends while you drag | Yes, for drag |
| `movement-overlaps` | Resize and move together, used by the tests | Yes, for move |

[Effects](../../docs/effects.md) explains the actions. The
[gallery](https://jturbide.github.io/niri-fx/gallery/) shows them moving.
