# Effects

NiriFX has 23 families of effects. A preset is one ready-made setting of a family,
and a look pairs an opening with a closing. Browse them all in the
[gallery](https://jturbide.github.io/niri-fx/gallery/) or the
[preset list](presets.md).

| Family | What the window does | Resize | Move and swap |
| --- | --- | --- | --- |
| Fragments | Breaks into squares, triangles, circles, stars and other pieces | Yes | Yes |
| Slices | Splits into strips that slide, fold or turn | Yes | Yes |
| Elastic | Bends and wobbles as one sheet | Yes | Yes |
| Distortion | Ripples, swirls, glitches or sends out a shockwave | Yes | Yes |
| Pixels | Wipes, coarsens or blows away as pixels | No | Yes |
| Dissolve | Erodes with glowing, frosted or inky edges | No | No |
| Iris | Opens and closes like a shutter | No | No |
| Wisps | Thins into smoke or ink threads | No | No |
| Hexagons | Breaks into a honeycomb | No | No |
| Burn | Burns away like paper | No | No |
| Glass | Cracks and falls in shards | No | No |
| Liquid | Pours and melts | No | No |
| Hologram | Is scanned in and out by a projector | No | No |
| Curl | Rolls and unrolls like a page | No | No |
| Sand | Crumbles from the top and pours into a dune | No | No |
| Ice | Freezes under feathered frost, then thins to lace | No | No |
| Fabric | Rips down its length; the two halves fall away | No | No |
| Smoke | Softens into drifting smoke, or gathers from it | No | No |
| Butterflies | Turns into a flock of butterflies that flies away | No | No |
| Portal | Passes through a ring of sparks | No | No |
| Lightning | Is struck by lightning and burns away along the cracks | No | No |
| Origami | Folds into a paper plane and flies off | No | No |
| Retro | Glides, burns, beams up, pours into a lamp and more, as desktops did with Compiz | No | Yes |

Every family supports opening and closing. Open, close and resize work in normal Niri.
Move, swap and drag need the [NiriFX session](session.md).

## Resize

![A window stretching into its new size](gifs/elastic-resize.gif)

Built-in looks leave your resize animation alone. To add one, open **Customize** in
Studio, set **Resize** to **NiriFX Style** and pick an effect. Pieces can break up the
whole window, only its edges (**Edge Rebuild**) or gently (**Soft Reflow**). Distortion
adds **Edge Ripple** and **Torsion**.

Niri plays the effect when a window changes to a new size, such as when you switch
column width or maximize. It does not follow the mouse while you drag an edge.

## Move and swap

![Two windows trading places as ribbons](gifs/native-swap-ribbon-transfer.gif)

**Move** runs when windows change place, including when you reorder columns. **Swap**
runs for Niri's `swap-window-left` and `swap-window-right` actions, and follows Move
unless you choose another effect for it. Two effects are never mixed between windows:
each window animates its own content.

The **Movement and swaps** collection has the presets tuned for this, such as Fragment
Wake, Ribbon Transfer and Spring Rebound.

## Drag

There are two ways to animate a window while you drag it.

**Continuous fragments** break the window into squares that trail behind your hand and
come back together when you let go. Choose **Gentle**, **Tear** or **Cascade** under
Move. They need square, unrotated pieces; other shapes play their normal move effect.

![Pieces trailing behind a dragged window](gifs/fragment-preview-tear.gif)

**Pointer wobble** bends the whole window like a sheet of rubber. Choose **Gentle**,
**Rubber Sheet** or **Release Settle**. **Wobbly Windows** ripples like cloth held where
you grab it, as in Compiz: a slow drag barely bends it, a hard shake stretches it far. It needs a session built from this version or later.

![A window bending as it is dragged](gifs/pointer-preview-rubber-sheet.gif)

If you select both, continuous fragments win. Move **Off** turns off fragments; Pointer
wobble **Off** turns off only the wobble.

## Classic Compiz looks

Six looks bring back the desktop effects of the Compiz years: **Compiz Classic** (Glide),
**Compiz Fire** (Burn), **Compiz Lamp** (Magic Lamp), **Compiz Beam** (Beam Up),
**Compiz Show** (Domino and Explode) and **Compiz Dream** (Curved Fold and Dream).

![Windows glide in, swap places, wobble as they are dragged, then burn away](gifs/native-compiz-fire.gif)

| Part | Normal Niri | NiriFX session |
| --- | --- | --- |
| Open, close and desktop timing | Yes | Yes |
| Resize and maximize wobble | Inside the window | Yes, past its edges too |
| Windows that wobble as they move | No | Yes |
| Swapped windows that pass in front of each other | No | Yes |
| Wobbly dragging | No | Yes |

Choosing a look sets open, close and timing. **Add matching resize, move, swap and drag**
in Studio adds the rest. On the command line, use
`profile --action-set compiz-classic` with `--include-resize`, `--include-movement`,
`--include-swap` and `--include-pointer`.

In the NiriFX session, maximizing bends the same cloth as dragging: the edges lag behind,
swing past the new size and settle. The bigger the change, the stronger the wobble. This
needs a spring resize together with a cloth drag style, as in these looks, and a session
from 0.29.0 or later. Studio's preview shows only the part inside the window.

Niri has no minimize, so Magic Lamp plays when a window opens or closes. The desktop cube
is not possible either: Niri workspace changes cannot use a shader yet. The effects are
original code that recreates how the old ones looked.

## Workspaces and overview

![Workspace, camera and overview motion](gifs/stock-balanced-motion.gif)

The **Desktop motion** collection also changes how fast Niri switches workspaces,
scrolls and opens the overview. Choose Gentle, Balanced or Playful Motion. This works
in normal Niri. Other looks leave those timings alone.

## Performance

Most effects are light, but they all cost more on large windows and high-resolution
displays. On a small integrated GPU (Radeon 610M) at 1080p, with a nearly full-screen
window, all 117 presets fit within a 60 Hz frame (16.7 ms). Core Detonation comes closest,
at 16.5 ms. At 1440p, Shattered Glass and more of the dense effects no longer fit in a
large window.

If a Fragments or Slices effect stutters, set **Drawing detail** to **Lighter**: in
**Customize**, open the **Detailed editor** and turn on **Advanced controls**. Pieces then
fly at one speed instead of three, and slices use about a third fewer, wider strips. For
other effects, lower the **Intensity** or choose another look. The [measurements](development/performance.md) have the details.
