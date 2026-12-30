# Fragment shapes

Turn window contents into triangles, circles, rectangles, hexagons, diamonds or
stars while keeping the Fragments gravity, spin, waves and release controls.
These controls require **NiriFX 0.12 or newer**. Update before importing their
settings; older releases do not include them.

In Studio, choose **Fragments**, then **Piece shape**. Open Advanced controls for
proportions, orientation and emergence timing. For a finished look, choose one of
the four presets below. Every preset preserves existing resize settings.

| Triangle Shatter | Circle Burst |
| --- | --- |
| ![Triangular pieces scatter and reconstruct the window](gifs/preset-triangle-shatter.gif) | ![Circular pieces emerge during an outward burst](gifs/preset-circle-burst.gif) |
| [Settings](../examples/triangle-shatter.json) | [Settings](../examples/circle-burst.json) |
| **Rectangle Confetti** | **Hex Swarm** |
| ![Elongated pieces tumble downward and reconstruct](gifs/preset-rectangle-confetti.gif) | ![Hexagonal fragments spread and orbit before returning](gifs/preset-hex-swarm.gif) |
| [Settings](../examples/rectangle-confetti.json) | [Settings](../examples/hex-swarm.json) |

## Choose a shape

| Shape | How it breaks apart |
| --- | --- |
| Square | Square cells; existing presets retain their original renderer and appearance. |
| Rectangle | Joined rectangular cells with adjustable proportions. |
| Triangle | Each rectangular cell splits into two independently moving triangles. |
| Circle / ellipse | Joined cells gradually become circular or elliptical silhouettes. |
| Hexagon | A joined honeycomb layout; proportions can stretch the hexagons. |
| Diamond / star | Joined cells gradually become diamond or five-point star silhouettes. |

Shapes keep the original window pixels inside each piece. They are not solid
colored particles. Opening reverses the breakup and restores the complete window.
Circles, ellipses, diamonds and stars emerge during flight so they do not punch
holes into the intact window. Their silhouettes reverse smoothly on reconstruction.

![Square, triangle and hexagon layouts at matched settings](gifs/compare-fragment-polygons.gif)

![Circle, diamond and star silhouettes at matched settings](gifs/compare-fragment-silhouettes.gif)

## Controls

| CLI flag | Meaning |
| --- | --- |
| `--fragment-shape` | `square`, `rectangle`, `triangle`, `circle`, `ellipse`, `hexagon`, `diamond` or `star`. |
| `--fragment-aspect` | Width / height from 0.25 to 4; 1 gives equal proportions. Square and circle ignore this stored value. |
| `--fragment-orientation` | Starting lattice angle from -180 to 180 degrees. This changes the cuts; rotation/spin controls their subsequent flight. |
| `--fragment-transition` | Fraction of a piece's local breakup time used to reveal its silhouette or rounding, from 0.05 to 0.6. Lower values reveal it sooner. |
| `--fragment-roundness` | Softens polygon corners toward a contained circle during flight. Circle, ellipse and star ignore it. Existing square presets retain their original rounded-corner behavior. |
| `--size-variation` | For shaped or rotated layouts, varies shrink during flight while keeping the starting partition joined. Existing unrotated square effects retain their unequal grid boundaries. |

Orientation turns the layout about the window center. Particle count is a target;
clipped border cells and the minimum piece size affect the actual total. Aspect
preserves nominal cell area, and triangles account for two pieces per grid cell.
In fixed-size mode, size describes the square root of nominal piece area.

![Tall rectangles, wide rectangles and elliptical fragments](gifs/compare-fragment-aspect.gif)

![Earlier and later emergence of star silhouettes](gifs/compare-fragment-emergence.gif)

```sh
python3 -m niri_fx preview --preset triangle-shatter --output /tmp/triangles.html
python3 -m niri_fx preview --preset circle-burst --fragment-shape star --output /tmp/stars.html
python3 -m niri_fx render --preset rectangle-confetti --fragment-aspect 3 > /tmp/confetti.kdl
```

These commands preview or export only. Use the [setup workflow](setup.md) to review
and apply the selected style, or select it in an existing shell picker after
re-registering or exporting the updated collection.

## Supported actions and cost

Opening and closing work on stock Niri. Native movement and swaps use the same
shape renderer through the [experimental compositor](../experimental/README.md).
Studio's older Canvas movement sketches support unrotated square fragments; use
the native recordings to judge shaped swaps.

Most native clips on this page were recorded on Niri 26.04, before the session moved to
26.12. Clips of the styles refreshed in 0.25 were recorded on 26.12.

| Triangle swap | Hexagon swap |
| --- | --- |
| ![Native triangular swap in the experimental compositor](gifs/native-swap-triangle-shatter.gif) | ![Native hexagonal swap in the experimental compositor](gifs/native-swap-hex-swarm.gif) |

NiriFX 0.13 adds shaped resize: the same joined geometry supports Full, Edge
Rebuild and Soft Reflow. Resize uses bounded interior motion and a stable border;
open/close scatter and waves do not apply. Choosing a shape never enables resize.
See the [explicit resize profiles](resize.md#shaped-resize).

Triangles draw two pieces per cell. Wide or tall pieces, travelling waves and
multiple release groups increase the bounded search work. A lower particle count
alone does not guarantee a cheaper shader. See [measurements](performance.md#fragment-shapes)
for tested GPU costs and their limits.

Custom SVG paths are future work. No SVG import is
available in this version; see the [roadmap](../ROADMAP.md).

## Mix two shapes

Choose a **Secondary shape** and increase **Shape mixture** in Studio. Zero
keeps the primary shape; one uses only the secondary; intermediate values choose
a deterministic mixture per cell. **Shape layout seed** changes that selection
without adding frame-to-frame randomness. These controls also apply to explicit
resize and experimental movement actions.

| Flag | Range |
| --- | --- |
| `--fragment-secondary` | Any built-in fragment shape |
| `--fragment-mix` | 0–1; default 0 |
| `--fragment-shape-seed` | Integer 0–65535; default 17 |

```sh
python3 -m niri_fx studio --preset mixed-confetti
python3 -m niri_fx preview --preset orbiting-shapes --fragment-mix 0.35 --output /tmp/mixture.html
python3 -m niri_fx render --preset mixed-confetti --fragment-shape-seed 42 > /tmp/mixture.kdl
```

Mixtures use a joined rectangular cell grid. A selected triangle cell yields
two triangle pieces; other cells yield one. The mixture describes cell selection,
not an exact percentage of pieces. Hexagons in a mixture emerge from those joined
cells; pure hexagon settings retain their honeycomb layout. Count remains an
approximate target. Choosing the same two shapes leaves the single-shape behavior
intact, and a zero mixture preserves existing shader paths.

![Square-only, mixed and triangle-only layouts with matched physics](gifs/compare-fragment-mixture.gif)

| Mixed Confetti swap | Orbiting Shapes swap |
| --- | --- |
| ![Native mixed square and triangle swap](gifs/native-swap-mixed-confetti.gif) | ![Native circle and hexagon swap](gifs/native-swap-orbiting-shapes.gif) |

[Mixed Confetti settings](../examples/mixed-confetti.json) ·
[Orbiting Shapes settings](../examples/orbiting-shapes.json)

Mixtures can cost more than a compact square effect. They use bounded inverse
lookup and deterministic selection shared by Python and Studio. Benchmarks measure
shader cost separately from compositor timing; see [performance](performance.md).
