# Full effect catalog

Prefer a lighter page? Use the [searchable, click-to-play gallery](https://jturbide.github.io/niri-fx/gallery/).
This reference keeps every preset and control comparison together. The
[preset reference](presets.md) lists exact IDs, timings, family capabilities and
JSON downloads for every built-in style and pairing.

## See it in motion

[Fragments](#fragment-styles) · [Slices](#slice-styles) · [Wobble](#elastic-styles) · [Reveals](#dissolve-and-iris-reveals) · [Pixels](#pixel-wipes-and-dust) · [Wisps](#wisps-and-currents) · [Distortions](#shockwaves-and-distortions) · [Light and materials](#light-and-materials) · [Profiles](#combine-different-actions) · [Compare the controls](#one-control-at-a-time) ·
[Custom examples](#three-custom-examples) · [Resize](#resize) ·
[Movement](#experimental-movement-and-swaps) · [Real workflows](#real-desktop-workflows) · [Install](../README.md#quick-start)

All **88 presets** have a recording. The [visual scenario index](showcases.md)
also helps you compare controls and choose a combination for everyday use,
strong explosions, drifting dust, subtle distortion or different open/close actions.

Opening and closing use the **Explosion** preset. Fragments keep pieces of the
window's actual texture, then reconstruct those pieces in their original places.
These clips use Studio's real shader renderer with synthetic content at 20 fps.

| Open · reconstruct | Close · explode |
| --- | --- |
| ![Opening reconstructs an intact window from fragments](gifs/opening.gif) | ![Closing explodes a window into fragments](gifs/closing.gif) |

### Fragment styles

Every loop closes and opens at that preset's configured timing. Start with
**Balanced** for an everyday burst, **Explosion** for a stronger outward blast,
or **Implosion** for an inward collapse.

| Subtle | Balanced | Dramatic |
| --- | --- | --- |
| ![Subtle: compact fragments separate and return](gifs/preset-subtle.gif) | ![Balanced: a medium-density outward burst](gifs/preset-balanced.gif) | ![Dramatic: a wider, denser burst](gifs/preset-dramatic.gif) |
| Compact · 360 pieces | Everyday · 720 pieces | Wide burst · 1,100 pieces |
| **Explosion** | **Implosion** | **Earth** |
| ![Explosion: a dense outward blast and reconstruction](gifs/preset-explosion.gif) | ![Implosion: pieces collapse into the center and return](gifs/preset-implosion.gif) | ![Earth: falling fragments with randomized spin](gifs/preset-earth.gif) |
| Outward blast · 1,200 pieces | Inward collapse · 1,000 pieces | Downward gravity · 600 pieces |
| **Black Hole** | **Space** | **Vortex** |
| ![Black Hole: fragments turn toward the center](gifs/preset-black-hole.gif) | ![Space: freely spinning fragments drift outward](gifs/preset-space.gif) | ![Vortex: fragments orbit into the center](gifs/preset-vortex.gif) |
| Center pull + turning | Outward drift + free spin | Center pull + orbit |
| **Confetti** | **Updraft** | |
| ![Confetti: a shower of small tumbling fragments](gifs/preset-confetti.gif) | ![Updraft: fragments rise and turn along their travel](gifs/preset-updraft.gif) | |
| Tumbling shower · 1,600 pieces | Upward pull + gentle orbit | |

Counts are targets, not exact totals; square tiles adapt to each window's shape.

**Release pieces in waves, move the burst origin, or spiral into a central collapse.**

| Directional Wave | Corner Burst | Orbital Collapse |
| --- | --- | --- |
| ![Directional Wave releases three sections from left to right](gifs/preset-directional-wave.gif) | ![Corner Burst explodes from an off-center origin](gifs/preset-corner-burst.gif) | ![Orbital Collapse spirals fragments into a central point](gifs/preset-orbital-collapse.gif) |
| 900 pieces · staged release | 1,200 pieces · lower-left origin | 1,400 pieces · 300° orbit |
| [Settings JSON](../examples/directional-wave.json) | [Settings JSON](../examples/corner-burst.json) | [Settings JSON](../examples/orbital-collapse.json) |

### Continuous fragment response

Studio lets you drag a synthetic window with Gentle, Tear or Cascade
response. These browser clips use native motion and mesh math through press,
pause, reversal and release. Real window dragging requires the NiriFX session;
the clips do not measure compositor performance.

| Gentle | Tear | Cascade |
| --- | --- | --- |
| ![Gentle delayed following](gifs/fragment-preview-gentle.gif) | ![Tear delayed following](gifs/fragment-preview-tear.gif) | ![Cascade delayed following](gifs/fragment-preview-cascade.gif) |
| [Recipe](../examples/profiles/continuous-gentle.json) | [Recipe](../examples/profiles/continuous-tear.json) | [Recipe](../examples/profiles/continuous-cascade.json) |

[Response controls and renderer limits](fragment-drag.md).

### Waves and varied fragments

Unequal pieces, travelling waves and seeded direction variation add more organic
motion. These controls also feed the separate native movement experiment.

| Tidal Fragments | Mosaic Burst | Chaotic Confetti |
| --- | --- | --- |
| ![Tidal Fragments travel along a broad wave](gifs/preset-tidal-fragments.gif) | ![Mosaic Burst uses unequal rectangular pieces](gifs/preset-mosaic-burst.gif) | ![Chaotic Confetti tumbles along varied paths](gifs/preset-chaotic-confetti.gif) |
| [Settings JSON](../examples/tidal-fragments.json) | [Settings JSON](../examples/mosaic-burst.json) | [Settings JSON](../examples/chaotic-confetti.json) |
| **Crosswind** | **Orbital Ribbons** | |
| ![Crosswind carries fragments sideways in a wave](gifs/preset-crosswind.gif) | ![Orbital Ribbons curve toward the center](gifs/preset-orbital-ribbons.gif) | |
| [Settings JSON](../examples/crosswind.json) | [Settings JSON](../examples/orbital-ribbons.json) | |

**Uniform / unequal cells / travelling wave.** Same starting preset and timing;
size variation and wave motion are shown separately.

![Comparison of uniform fragments, unequal cells and a travelling wave](gifs/compare-fragment-variation.gif)

### Piece shapes and spatial releases

**Pixel Dust** shrinks into fine debris; **Bubble Burst** rounds the textured
pieces. **Core Detonation** spreads outward from the burst origin, while
**Checker Scatter** releases alternating spatial groups. Each rebuilds an intact window.

| Pixel Dust | Bubble Burst |
| --- | --- |
| ![Tiny fragments shrink and rise](gifs/preset-pixel-dust.gif) | ![Rounded texture fragments burst outward](gifs/preset-bubble-burst.gif) |
| [Settings JSON](../examples/pixel-dust.json) | [Settings JSON](../examples/bubble-burst.json) |
| **Core Detonation** | **Checker Scatter** |
| ![A staged explosion spreads from the center](gifs/preset-core-detonation.gif) | ![Checkerboard groups break apart in sequence](gifs/preset-checker-scatter.gif) |
| [Settings JSON](../examples/core-detonation.json) | [Settings JSON](../examples/checker-scatter.json) |

**Square / rounded / extra shrink.** Same timing, density, seed and trajectory;
only the named shape control changes.

![Fragment corner rounding and shrink comparison](gifs/compare-fragment-shapes.gif)

**Core / outer regions / diagonal.** Compare three spatial release sequences.
The Checker Scatter preset above releases alternating groups of pieces.

![Center-out, inward and diagonal release comparison](gifs/compare-fragment-release.gif)

### Fragment shapes

Choose a joined triangular or hexagonal layout, rectangular confetti, or a
silhouette that emerges as pieces separate. All four presets preserve existing resize settings.
The [shape guide](fragment-shapes.md) covers every choice, CLI flag and comparison.

| Triangle Shatter | Circle Burst | Rectangle Confetti | Hex Swarm |
| --- | --- | --- | --- |
| ![Triangle Shatter](gifs/preset-triangle-shatter.gif) | ![Circle Burst](gifs/preset-circle-burst.gif) | ![Rectangle Confetti](gifs/preset-rectangle-confetti.gif) | ![Hex Swarm](gifs/preset-hex-swarm.gif) |
| [Settings](../examples/triangle-shatter.json) | [Settings](../examples/circle-burst.json) | [Settings](../examples/rectangle-confetti.json) | [Settings](../examples/hex-swarm.json) |

![Compare joined square, triangle and hexagon layouts](gifs/compare-fragment-polygons.gif)

![Compare circle, diamond and star silhouettes](gifs/compare-fragment-silhouettes.gif)

![Compare piece proportions](gifs/compare-fragment-aspect.gif)

![Compare silhouette emergence timing](gifs/compare-fragment-emergence.gif)

**Fragment Wake.** Triangular pieces form a directional wake. Stock opening and
closing use the same shaped renderer; native movement is a separate experimental
action.

![Fragment Wake stock opening and closing](gifs/preset-fragment-wake.gif)

### Mixed shapes

**Mixed Confetti** combines squares and triangles with downward gravity.
**Orbiting Shapes** combines circles and hexagons around a central attraction.
Both preserve existing resize settings. [Mixture controls](fragment-shapes.md#mix-two-shapes).

| Mixed Confetti | Orbiting Shapes |
| --- | --- |
| ![Mixed square and triangle confetti](gifs/preset-mixed-confetti.gif) | ![Orbiting circle and hexagon pieces](gifs/preset-orbiting-shapes.gif) |
| [Settings](../examples/mixed-confetti.json) | [Settings](../examples/orbiting-shapes.json) |

![Matched square-only, mixed and triangle-only breakup](gifs/compare-fragment-mixture.gif)

### One control at a time

These synchronized comparisons use the **same texture, seed, timing and other
settings within each row**. Each closes, pauses and reconstructs; only the named
control changes. They are examples of settings, not additional built-in presets.

**Particle count — 180 / 720 / 2,400.** Fewer pieces give a chunky breakup;
more pieces produce a finer cloud. This is a visual comparison, not a benchmark.

![Synchronized comparison of 180, 720 and 2400 target particles with otherwise identical settings](gifs/compare-density.gif)

**Gravity direction — down / center / outward.** Fall like debris, collapse
into a central point, or spread in every direction.

![Same fragments under downward gravity, center attraction and outward space motion](gifs/compare-gravity.gif)

**Gravity strength — 0.3× / 1× / 2×.** The same downward direction ranges from
a gentle fall to a stronger pull. Strength is an artistic multiplier.

![Same downward gravity at strengths 0.3, 1 and 2](gifs/compare-strength.gif)

**Rotation — none / random / follow travel.** Larger pieces make the change in
orientation easier to see; all three use the same 180-particle target.

![Larger fragments with no rotation, random spin and orientation following travel](gifs/compare-rotation.gif)

**Burst origin — center / upper left / lower right.** Move the point from which
pieces scatter and around which they orbit; everything else is held constant.

![Identical bursts with centered, upper-left and lower-right origins](gifs/compare-origin.gif)

### Three custom examples

Combine the controls to create your own style. These downloadable examples use
the Fragments family; they are separate from the built-in presets. **Resize is off
in all three.** The JSON files contain the exact parameters used for the GIFs.

| Meteor Shower | Orbit Burst | Reverse Gravity |
| --- | --- | --- |
| ![Meteor Shower: dense tumbling fragments accelerate downward](gifs/recipe-meteor-shower.gif) | ![Orbit Burst: outward fragments sweep around the window center](gifs/recipe-orbit-burst.gif) | ![Reverse Gravity: spinning fragments rise and arc upward](gifs/recipe-reverse-gravity.gif) |
| 1,800 pieces · 1.7× down · 540° spin | 1,500 pieces · outward drift · 180° orbit | 1,000 pieces · 1.55× up · −70° orbit |
| [Settings JSON](../examples/meteor-shower.json) | [Settings JSON](../examples/orbit-burst.json) | [Settings JSON](../examples/reverse-gravity.json) |

From the checkout, add an example to iRiS and then select it in Settings:

```sh
python3 -m niri_fx register --custom examples/meteor-shower.json
```

Use the other JSON filenames to add those styles too. Registration does not
activate an effect. [Preview commands and standalone export instructions](../examples/README.md)
let you try the same examples without iNiR or any desktop configuration changes.

### Hexagonal breakup

Hexagon Burst separates the window into spinning hexagonal tiles. Hive Collapse
pulls the same lattice inward. Radius, spread, rotation and stagger are adjustable.

| Hexagon Burst | Hive Collapse |
| --- | --- |
| ![Hexagonal tiles burst outward](gifs/preset-hexagon-burst.gif) | ![Hexagonal tiles collapse inward](gifs/preset-hive-collapse.gif) |
| [Settings](../examples/hexagon-burst.json) | [Settings](../examples/hive-collapse.json) |

### Slice styles

Whole strips slide, rotate and reassemble. **Slide Apart alternates adjacent
horizontal strips**; **Split Curtain** separates the window into outward-moving halves.
Choose random directions, release order, unequal widths and travelling waves.
Slices supports stock Niri open/close and optional Accordion Resize. Native movement uses the experimental build.

| Slide Apart | Alternating Blinds | Diagonal Shear |
| --- | --- | --- |
| ![Adjacent horizontal strips slide in alternating directions](gifs/preset-slide-apart.gif) | ![Vertical strips travel alternately and rotate](gifs/preset-alternating-blinds.gif) | ![Diagonal strips shear away](gifs/preset-diagonal-shear.gif) |
| [Settings JSON](../examples/slide-apart.json) | [Settings JSON](../examples/alternating-blinds.json) | [Settings JSON](../examples/diagonal-shear.json) |
| **Split Curtain** | **Ribbon Wave** | **Shuffled Slats** |
| ![Split Curtain separates strips outward](gifs/preset-split-curtain.gif) | ![Ribbon Wave moves alternating strips along a wave](gifs/preset-ribbon-wave.gif) | ![Shuffled Slats uses unequal sizes and random directions](gifs/preset-shuffled-slats.gif) |
| [Settings JSON](../examples/split-curtain.json) | [Settings JSON](../examples/ribbon-wave.json) | [Settings JSON](../examples/shuffled-slats.json) |
| **Venetian Sweep** | | |
| ![Venetian Sweep releases vertical strips from the center](gifs/preset-venetian-sweep.gif) | | |
| [Settings JSON](../examples/venetian-sweep.json) | | |

**Hinges and shutters.** Rotate around either end, compress strip width, or
combine both with travelling waves and staggered release. These are 2D strip
transforms, not a 3D page-turn simulation.

| Hinged Fan | Venetian Shutter |
| --- | --- |
| ![Strips rotate around one end like a fan](gifs/preset-hinged-fan.gif) | ![Strips narrow into a center-first shutter](gifs/preset-venetian-shutter.gif) |
| [Settings JSON](../examples/hinged-fan.json) | [Settings JSON](../examples/venetian-shutter.json) |
| **Ribbon Fold** | **Zipper** |
| ![Vertical ribbons rotate and narrow](gifs/preset-ribbon-fold.gif) | ![Alternating strips separate in a zipper sequence](gifs/preset-zipper.gif) |
| [Settings JSON](../examples/ribbon-fold.json) | [Settings JSON](../examples/zipper.json) |

**Hinge position — first end / center / other end.** Same strip rotation and travel.

![Three slice hinge positions compared](gifs/compare-slice-hinges.gif)

**Width collapse — none / half / full.** Watch shutter strips become progressively thinner.

![Three slice width-collapse strengths compared](gifs/compare-slice-collapse.gif)

**Direction — split halves / alternate / random.** Each random strip chooses its
own direction; there is no forced 50/50 distribution.

![Slice direction comparison with otherwise identical settings](gifs/compare-slice-directions.gif)

**Release order — forward / center / random.** Control where separation begins.

![Slice release order comparison](gifs/compare-slice-order.gif)

**Slice count — 4 / 12 / 32.** Same timing, texture and alternating motion.

![Comparison of four, twelve and thirty-two slices](gifs/compare-slice-count.gif)

**Ribbon Transfer.** Alternating strips reveal and clear the window. Its
directional movement controls apply only in the experimental compositor.

![Ribbon Transfer stock opening and closing](gifs/preset-ribbon-transfer.gif)

### Elastic styles

A Compiz-inspired spring feel: bend the whole window, let it oscillate, then
settle. Tune strength, frequency, damping and axis. These are timed open/close
shaders; native swaps use the experimental compositor. For drag response, use the
[pointer extension](pointer-wobble.md). Use Elastic Stretch for animated size changes.

| Spring Wobble | Rubber Band | Jelly |
| --- | --- | --- |
| ![Spring Wobble bends and settles](gifs/preset-spring-wobble.gif) | ![Rubber Band stretches sideways](gifs/preset-rubber-band.gif) | ![Jelly oscillates in both axes](gifs/preset-jelly.gif) |
| [Settings JSON](../examples/spring-wobble.json) | [Settings JSON](../examples/rubber-band.json) | [Settings JSON](../examples/jelly.json) |

Twist around the center or a corner, add spatial ripples, and exaggerate spring
stretching. **Transform origin** controls rotation, stretching and collapse;
it does not pin an edge to the pointer or simulate cloth.

| Twist Snap | Flag Wave |
| --- | --- |
| ![A window twists and springs back](gifs/preset-twist-snap.gif) | ![Whole-window ripples resemble a waving flag](gifs/preset-flag-wave.gif) |
| [Settings JSON](../examples/twist-snap.json) | [Settings JSON](../examples/flag-wave.json) |
| **Corner Spring** | **Accordion** |
| ![Rotation and stretching use a lower-corner origin](gifs/preset-corner-spring.gif) | ![Repeated bends combine with strong elastic stretching](gifs/preset-accordion.gif) |
| [Settings JSON](../examples/corner-spring.json) | [Settings JSON](../examples/accordion.json) |

**Simple bend / twist / ripple.** Matched timing and spring settings, with one
added control in each comparison panel.

![Elastic twist and spatial ripple comparison](gifs/compare-elastic-transforms.gif)

**Same duration, different springs:** compare all three at matched timing.

![Synchronized Spring Wobble, Rubber Band and Jelly comparison](gifs/compare-elastic.gif)

[Controls and CLI examples](effect-controls.md) explain how to tune these
styles. Built-ins preserve existing resize settings.

**Momentum Glide.** A restrained elastic arrival and exit. Experimental movement
adds directional emphasis; this preview shows stock opening and closing.

![Momentum Glide stock opening and closing](gifs/preset-momentum-glide.gif)

### Dissolve and iris reveals

Erode the window through seeded noise, or reveal it with an aspect-correct mask.
These are stock Niri open/close shaders; existing resize settings are preserved.

| Noise Dissolve | Ember Erosion | Frost Vanish |
| --- | --- | --- |
| ![Noise erodes and rebuilds the window](gifs/preset-noise-dissolve.gif) | ![Charcoal and white edges follow layered erosion](gifs/preset-ember-erosion.gif) | ![A cool edge sweeps through fine noise](gifs/preset-frost-vanish.gif) |
| [Settings](../examples/noise-dissolve.json) | [Settings](../examples/ember-erosion.json) | [Settings](../examples/frost-vanish.json) |
| **Iris Bloom** | **Diamond Turn** | **Portal Out** |
| ![Circular reveal closes inward and reconstructs](gifs/preset-iris-bloom.gif) | ![A rotating diamond mask reveals the window](gifs/preset-diamond-turn.gif) | ![An off-center hole expands and closes](gifs/preset-portal-out.gif) |
| [Settings](../examples/iris-bloom.json) | [Settings](../examples/diamond-turn.json) | [Settings](../examples/portal-out.json) |

**Noise size — 12 / 32 / 90 logical pixels.** Direction, color and timing stay fixed.

![Fine, medium and broad dissolution patterns](gifs/compare-dissolve-scale.gif)

**Reveal shape — circle / diamond / square.** Same origin, softness and timing.

![Three iris mask shapes compared](gifs/compare-iris-shapes.gif)

**Ember defaults to charcoal and white.** Adjust hue, saturation and brightness
for a white, black or warm edge. Layered noise and flowing detail shape the erosion.
Frost keeps its cool, fine-grained look.

![White, black and warm Ember edge palettes](gifs/compare-ember-palette.gif)

<details>
<summary>Compare erosion flow: still field, gentle flow and stronger flow</summary>

Only flow changes: **0 / 0.7 / 1.4**, with the same monochrome edge and timing.
Zero stops the noise field's travel; the window still erodes and reconstructs.

![Ember noise field with zero, medium and strong flow](gifs/compare-dissolve-flow.gif)

</details>

### Pixel wipes and dust

A radial grid wipe, progressive pixelation, or fine grains drifting on the wind.
Choose the starting point, wipe direction, grain size, randomness and dust travel.
The origin is a configured point in the window, not the live mouse pointer.

| Pixel Wipe | Pixelate | Dust Drift |
| --- | --- | --- |
| ![A radial wave removes and rebuilds grid pixels](gifs/preset-pixel-wipe.gif) | ![A window pixelates into disappearing blocks](gifs/preset-pixelate.gif) | ![Window-textured dust lifts away from a moving front](gifs/preset-dust-drift.gif) |
| [Settings](../examples/pixel-wipe.json) | [Settings](../examples/pixelate.json) | [Settings](../examples/dust-drift.json) |

![Pixel wipe, pixelation and drifting dust at the same grain size and timing](gifs/compare-pixel-modes.gif)

<details>
<summary>Compare wipe direction, dust size and wind</summary>

**Wipe direction — center out / edges in / left to right.** This controls the
release front, independently of dust travel.

![Pixel wipe release fronts from the center, edges and left](gifs/compare-pixel-directions.gif)

**Dust size — 4 / 8 / 16 logical pixels.** Travel stays at eight cells, so larger
grains also travel farther in pixels. Timing and wind stay fixed.

![Fine, medium and coarse window-textured dust](gifs/compare-dust-size.gif)

**Wind — up / right / down.** All three keep the same left-to-right release front.

![Dust travels upward, rightward or downward from the same release front](gifs/compare-dust-wind.gif)

</details>

### Wisps and currents

Threaded erosion and flowing texture distortion produce wisps. Adjust curl,
drift, thread density, direction and highlight color; the original texture alpha
is preserved. These are shader flows, not a fluid simulation.

| Ghost Wisps | Ink Current |
| --- | --- |
| ![Pale curling threads carry the window away](gifs/preset-ghost-wisps.gif) | ![Dark diagonal currents dissolve and rebuild the window](gifs/preset-ink-current.gif) |
| [Settings](../examples/ghost-wisps.json) | [Settings](../examples/ink-current.json) |

<details>
<summary>Compare wisp curl and white, ink or teal threads</summary>

**Curl — 0 / 0.8 / 1.6.** Direction, thread density and color stay fixed.

![Wisp flow with zero, medium and strong curl](gifs/compare-wisp-curl.gif)

**Palette — white / ink / teal.** Hue, saturation and brightness define the
highlight palette; the source window texture is the same in every panel.

![The same wisps with white, dark and teal highlights](gifs/compare-wisp-palette.gif)

</details>

### Vortex and swirl

Vortex Fold contracts and twists the whole texture into a spiral. Soft Swirl
uses less contraction, a gentler opposite turn and shorter timing. Both use stock
open/close shaders; opening unwinds the same path.

| Vortex Fold | Soft Swirl |
| --- | --- |
| ![A strong spiral collapse and reconstruction](gifs/preset-vortex-fold.gif) | ![A gentle counterclockwise swirl](gifs/preset-soft-swirl.gif) |
| [Settings](../examples/vortex-fold.json) | [Settings](../examples/soft-swirl.json) |

The comparison changes only twist: negative, zero, positive. Contraction,
timing and falloff stay fixed. At zero twist the window simply shrinks and fades.

![Counterclockwise, contraction only and clockwise compared](gifs/compare-vortex-twist.gif)

The same shader can deform a native swap in the optional experimental compositor:

![Two windows curl and reconstruct while exchanging columns](gifs/native-swap-vortex-fold.gif)

Most native clips on this page were recorded on Niri 26.04, before the session moved to
26.12. Clips of the styles refreshed in 0.25 were recorded on 26.12.

[Control reference](effect-controls.md#distortion) · [Movement requirements](movement.md)

### Shockwaves and distortions

Bend the actual window texture with an expanding shock front, concentric ripples
or travelling planar waves. Control displacement, wavelength, falloff and origin.
Distortion uses stock Niri open/close, optional Ripple, Edge Ripple or Torsion Resize and experimental native movement.

| Shockwave | Ripple Collapse | Wave Fold |
| --- | --- | --- |
| ![An expanding ring warps and clears the window](gifs/preset-shockwave.gif) | ![Concentric ripples distort a fading window](gifs/preset-ripple-collapse.gif) | ![Travelling waves fold and restore the window texture](gifs/preset-wave-fold.gif) |
| [Settings](../examples/shockwave.json) | [Settings](../examples/ripple-collapse.json) | [Settings](../examples/wave-fold.json) |

![Shock front, radial ripples and planar waves with matched settings](gifs/compare-distortion-patterns.gif)

<details>
<summary>Compare distortion strength and shockwave origins</summary>

**Ripple displacement — 0 / 28 / 56 logical pixels.** At zero, the fade remains
without texture warping. Wavelength, falloff and timing stay fixed.

![Ripple Collapse with no warp, medium warp and strong warp](gifs/compare-distortion-strength.gif)

**Shockwave origin — center / near the left edge / lower corner.** The origin is
a configured window-relative point; it does not follow the pointer.

![Shockwaves originating at the center, left and lower corner](gifs/compare-shockwave-origin.gif)

</details>

[Burn My Windows](https://github.com/Schneegans/Burn-My-Windows) supplied the visual
references for pixel wipes, disintegration and wisps. These NiriFX shaders are
original implementations; no upstream shaders or preview assets are bundled.
[Controls and limits](effect-controls.md).

### Light and materials

Five families use light, shadow and depth: fire, glass, liquid, holograms and paper.
They open and close windows in normal Niri. Intensity, detail size and glow color
are adjustable. [Controls and GPU cost](effect-controls.md#light-and-material-effects).

| Burn Away | Shattered Glass | Molten Pour |
| --- | --- | --- |
| ![Fire burns the window away from the bottom up](gifs/preset-burn-away.gif) | ![A window cracks into 3D shards that catch the light](gifs/preset-shattered-glass.gif) | ![A window melts into glossy liquid and drips away](gifs/preset-molten-pour.gif) |

| Hologram Scan | Page Roll | Blue Flame |
| --- | --- | --- |
| ![A projector beam draws the window as a hologram](gifs/preset-hologram-scan.gif) | ![A window peels up and rolls away like paper](gifs/preset-page-roll.gif) | ![The same slow burn in cold blue flame](gifs/preset-blue-flame.gif) |

| Liquid Gold | Emerald Scan |
| --- | --- |
| ![A window turns to gold as it melts](gifs/preset-liquid-gold.gif) | ![A green hologram scan](gifs/preset-emerald-scan.gif) |

### Combine different actions

Open with Spring Wobble and close with Ember Erosion in the same profile.
Studio includes independent action editing, undo/redo, parameter reset,
search, favorites and a pinned A/B comparison. [Profile guide](profiles.md).

![One profile opens with spring motion and closes with ember erosion](gifs/profile-spring-and-ember.gif)

Built-in pairings can be selected by name with `--profile`, through the
terminal guide's `profiles` menu, or in Studio and the existing pickers. These loops
show both actions using their own timing. **Existing resize settings are preserved.**
See the [complete pairing table](profiles.md#choose-a-finished-pairing).

| Fragment Flow | Geometric Flow | Ribbon Current |
| --- | --- | --- |
| ![Balanced fragments arrive and implode on close](gifs/profile-fragment-flow.gif) | ![Triangles assemble and hexagons drift away](gifs/profile-geometric-flow.gif) | ![Waving ribbons arrive and alternating strips leave](gifs/profile-ribbon-current.gif) |
| **Soft Landing** | **Pixel Shuffle** | **Ribbon Exit** |
| ![A gentle elastic arrival and a frosted exit](gifs/profile-soft-landing.gif) | ![Pixels reveal and coarsen away](gifs/profile-pixel-shuffle.gif) | ![Alternating strips arrive and fold away](gifs/profile-ribbon-exit.gif) |

| Burst and Drift | Frost and Fragments | Ghost and Shockwave |
| --- | --- | --- |
| ![Dust Drift closes the window and Explosion reconstructs it](gifs/profile-burst-and-drift.gif) | ![Pixel Dust closes the window and Frost Vanish reconstructs it](gifs/profile-frost-and-fragments.gif) | ![Shockwave closes the window and Ghost Wisps reconstructs it](gifs/profile-ghost-and-shockwave.gif) |
| Open: Explosion · Close: Dust Drift | Open: Frost Vanish · Close: Pixel Dust | Open: Ghost Wisps · Close: Shockwave |
| [Import JSON](../examples/profiles/burst-and-drift.json) | [Import JSON](../examples/profiles/frost-and-fragments.json) | [Import JSON](../examples/profiles/ghost-and-shockwave.json) |

Thirteen looks added in 0.24 cover quiet, geometric, atmospheric and playful
styles. They all work in normal Niri.

| Snappy | Spotlight | Event Horizon |
| --- | --- | --- |
| ![Fast and quiet; windows simply settle in and out](gifs/profile-snappy.gif) | ![A circle opens onto the window, then closes to a point](gifs/profile-spotlight.gif) | ![Windows unwind from a swirl and are pulled back into it](gifs/profile-event-horizon.gif) |

| Sliding Halves | Window Blinds | Lost Signal |
| --- | --- | --- |
| ![Two halves slide together, then slide apart](gifs/profile-sliding-halves.gif) | ![Slats turn open in place, then shut](gifs/profile-window-blinds.gif) | ![A brief glitch tunes in; colors split on exit](gifs/profile-lost-signal.gif) |

| Ink Wash | Slow Burn | Honeycomb |
| --- | --- | --- |
| ![The window fills in around an ink blot, then soaks away](gifs/profile-ink-wash.gif) | ![Glowing edges burn the window in and out](gifs/profile-slow-burn.gif) | ![Hexagon cells lock together, then fold inward](gifs/profile-honeycomb.gif) |

| Gravity Drop | Tile Sweep | Starfall |
| --- | --- | --- |
| ![Pieces rise into place, then fall away](gifs/profile-gravity-drop.gif) | ![Small tiles build the window from one side to the other](gifs/profile-tile-sweep.gif) | ![Stars gather into a window, then rain down](gifs/profile-starfall.gif) |

| Jelly Twist |
| --- |
| ![A wobbly arrival and a twisting exit](gifs/profile-jelly-twist.gif) |

Seven looks use the light and material effects.

| Breaking Glass | Holodeck | Paper To Ash |
| --- | --- | --- |
| ![Shards fly together, then the window cracks and falls](gifs/profile-breaking-glass.gif) | ![A projector scans the window in and beams it out](gifs/profile-holodeck.gif) | ![A page unrolls, then burns to ash](gifs/profile-paper-to-ash.gif) |

| Inferno | Spirit Fire | Molten Gold |
| --- | --- | --- |
| ![Fire uncovers the window, then burns it away](gifs/profile-inferno.gif) | ![The same slow burn in cold blue flame](gifs/profile-spirit-fire.gif) | ![The window turns to gold as it pours in and melts away](gifs/profile-molten-gold.gif) |

| Scan And Shatter |
| --- |
| ![A hologram becomes solid, then breaks like glass](gifs/profile-scan-and-shatter.gif) |

[Preview or export these profiles](../examples/profiles/README.md).

### Resize

The fragment resize shader breaks up the old window texture and rebuilds the
contents at the new size.

<img src="gifs/resize.gif" alt="Fragments break apart and reconstruct the window at its new size" width="560">

Choose **Resize effect** in Studio or pass `--resize` when saving/rendering a
style. Leaving resize unset preserves the current Niri resize behavior.

Three styles let you choose how much of the window breaks apart. These example
profiles include resize; importing previews the choice, and applying the profile
activates it on the desktop.

| Full Breakup | Edge Rebuild | Soft Reflow |
| --- | --- | --- |
| ![Full Breakup fragments the whole window during resize](gifs/resize-full.gif) | ![Edge Rebuild concentrates fragments around changing edges](gifs/resize-edge.gif) | ![Soft Reflow keeps a readable window beneath lighter fragments](gifs/resize-soft.gif) |
| Whole-window effect | Preserves the center | Gentler blend |
| [Import JSON](../examples/resize-full.json) | [Import JSON](../examples/resize-edge.json) | [Import JSON](../examples/resize-soft.json) |

The experimental renderer also keeps geometry and material state through
interrupted resize requests:

| Minimum width | Minimum height | Retained fragments | Retained triangles |
| --- | --- | --- | --- |
| [Baseline and updated](gifs/native-resize-minimum-width-comparison.gif) | [Baseline and updated](gifs/native-resize-minimum-height-comparison.gif) | [Baseline and updated](gifs/native-resize-material-fragments-comparison.gif) | [Baseline and updated](gifs/native-resize-material-triangles-comparison.gif) |

These native pairs use verified v0.19.0 and updated builds with the same settings.
[Evidence and limits](validation.md#retained-material-acceptance-020).

[Resize continuing into close](gifs/native-resize-close-comparison.gif) compares
the preserved snapshot behavior with the current experimental handoff at the same
configured speed. [Requirements and limits](resize.md#closing-during-resize).

### Experimental movement and swaps

**Native column swap — requires the patched Niri build.** Two real synthetic
demo clients deconstruct, exchange columns and reconstruct inside a nested
compositor. Both streams overlap during the swap; particles are still rendered
per window, with no shared collision simulation or particle-level interleaving.

![Two real demo windows fragment, exchange columns and reconstruct in patched Niri](gifs/native-swap.gif)

**Wave and spring styles**, recorded with the experimental Niri build:

| Crosswind | Orbital Ribbons | Spring Wobble |
| --- | --- | --- |
| ![Native Crosswind swap](gifs/native-swap-crosswind.gif) | ![Native Orbital Ribbons swap](gifs/native-swap-orbital-ribbons.gif) | ![Native Spring Wobble swap](gifs/native-swap-spring-wobble.gif) |
| Sideways fragment wave | Curved fragment streams | Continuous elastic windows |

**Rounded fragments, staged bursts and twisting windows:**

| Bubble Burst | Core Detonation | Twist Snap |
| --- | --- | --- |
| ![Rounded fragments swap in native Niri](gifs/native-swap-bubble-burst.gif) | ![Center-released fragments exchange columns](gifs/native-swap-core-detonation.gif) | ![Twisting elastic windows swap columns](gifs/native-swap-twist-snap.gif) |
| Rounded texture pieces | Staged breakup | Opaque spring rotation |

**Movement collection:** these five styles reuse the open/close renderers with
shorter, partial deformation paths. The clips below are actual nested Niri
column swaps at each preset's 620–720 ms timing. They show timed rearrangement,
using the shared Move renderer, not the independent Swap selection. They do not
demonstrate continuous pointer dragging or shared particles between windows.

| Ribbon Cascade | Spring Rebound | Pixel Relay |
| --- | --- | --- |
| ![Staggered alternating strips exchange columns](gifs/native-swap-ribbon-cascade.gif) | ![Whole windows stretch and rebound during a swap](gifs/native-swap-spring-rebound.gif) | ![Trailing coarse pixels break up and restore during a swap](gifs/native-swap-pixel-relay.gif) |
| **Ripple Transit** | **Vortex Transit** | |
| ![Radial ripples deform two windows during a swap](gifs/native-swap-ripple-transit.gif) | ![Two windows twist inward and restore while exchanging columns](gifs/native-swap-vortex-transit.gif) | |

Their stock open/close versions traverse the full effect:

| Ribbon Cascade | Spring Rebound | Pixel Relay |
| --- | --- | --- |
| ![Ribbon Cascade opening and closing](gifs/preset-ribbon-cascade.gif) | ![Spring Rebound opening and closing](gifs/preset-spring-rebound.gif) | ![Pixel Relay opening and closing](gifs/preset-pixel-relay.gif) |
| [Settings](gallery/presets/nirifx-preset-ribbon-cascade.json) | [Settings](gallery/presets/nirifx-preset-spring-rebound.json) | [Settings](gallery/presets/nirifx-preset-pixel-relay.json) |
| **Ripple Transit** | **Vortex Transit** | |
| ![Ripple Transit opening and closing](gifs/preset-ripple-transit.gif) | ![Vortex Transit opening and closing](gifs/preset-vortex-transit.gif) | |
| [Settings](gallery/presets/nirifx-preset-ripple-transit.json) | [Settings](gallery/presets/nirifx-preset-vortex-transit.json) | |

[Movement settings and previews](movement.md#movement-presets-and-general-rearrangement).

**Studio concept comparison — Crosswind / Orbital Ribbons / Tidal Fragments.**
This is the Canvas choreography preview, separate from the native recordings.

![Three labelled Studio swap concepts](gifs/compare-swap-styles.gif)

**Studio design concepts:** the two clips below show the intended move/swap
choreography. They are Canvas previews, with different trajectories and particle
ordering from the native patch. Saving them does not install movement effects.

| Move concept | Swap concept |
| --- | --- |
| ![Studio concept of one fragmented window moving between columns](gifs/move-concept.gif) | ![Studio concept of two fragment streams swapping columns](gifs/swap-concept.gif) |

See [the experimental build and limitations](../experimental/README.md) before
trying native movement. Direct dragging and seamless interrupted swaps remain
future work. The standard installation uses stock Niri.

All clips use synthetic content; GIF scaling and palette reduction affect fine
edges. [Recording details and reproduction commands](gifs/README.md).

### Real desktop workflows

**Studio: import → tune one action → compare A/B → Undo/Redo → export.**
This recording uses the actual controls and download buttons with the
[Burst and Drift profile](../examples/profiles/burst-and-drift.json).

![Studio imports a profile, edits its closing wind, compares the original, undoes and exports](gifs/workflow-studio-profile.gif)

Choose Preserve, NiriFX Style or Off independently for each action:

![Independent action choices and portable exports](gifs/workflow-action-choices.gif)

**Choose a style from your shell.** Select mixed-action profiles in iRiS, search
presets and Undo changes in DMS, or use Noctalia's Niri Animations picker.
The iRiS and DMS clips use the shells' real UI components in isolated demo windows;
the Noctalia clip uses its running shell. The iRiS cards show timing previews.
[Setup guides](scenarios.md) · [Tested versions and details](validation.md#workflow-and-compositor-scenarios)

| iRiS · mixed profiles and return to Snappy | DMS · search, apply, Undo and Studio |
| --- | --- |
| ![iRiS selects Burst and Drift, Frost and Fragments, then restores Snappy](gifs/workflow-iris.gif) | ![DMS searches Balanced, applies it, undoes it and launches Studio](gifs/workflow-dms.gif) |

![Noctalia selects a custom mixed-action profile and returns to the base configuration](gifs/workflow-noctalia.gif)

**See how transparent windows break apart.** These stock Niri recordings show
fragments and wisps around transparent margins and a gap between two shapes.
Resize is off in both examples.

| Fragment explosion | Ghost Wisps |
| --- | --- |
| ![Stock Niri reconstructs and explodes a window with transparent margins](gifs/stock-transparent-fragments.gif) | ![Stock Niri wisps preserve a synthetic window's transparent gutter](gifs/stock-transparent-wisps.gif) |

More cases: [wide Shockwave](gifs/stock-wide-shockwave.gif),
[tall Pixel Wipe](gifs/stock-tall-pixels.gif), and
[Frost at 1.5× scale](gifs/stock-fractional-frost.gif).
The Frost example uses a single scaled output; mixed-monitor testing is still planned.

**Change direction or close a moving window.** These experimental Niri recordings
show windows reconstructing after repeated moves and after one window closes.
Interrupted effects retain their phase and seed; direction impulses blend on retarget.
The experimental compositor also preserves sampled tile/column position velocity
through interrupted moves. Acceleration, camera motion and direct dragging remain
separate work; see [movement behavior](movement.md).

| Reverse direction during movement | Close during movement |
| --- | --- |
| ![Two fragmenting windows reverse direction and finish reconstructed](gifs/native-interrupted.gif) | ![One moving window closes while its neighbor finishes reconstructing](gifs/native-close-during-move.gif) |

The [scenario index](showcases.md) maps the gallery to practical
choices. See the [roadmap](../ROADMAP.md) for planned improvements.

## New ways to resize and swap

These profiles include Elastic Stretch, Accordion Resize or Ripple Resize on
stock Niri's animated size changes. They do not add pointer-driven wobble while dragging an edge.

![Elastic, accordion and ripple resize compared](gifs/compare-resize-families.gif)

[Elastic profile](../examples/profiles/elastic-resize.json) ·
[Accordion profile](../examples/profiles/accordion-resize.json) ·
[Ripple profile](../examples/profiles/ripple-resize.json) · [Resize guide](resize.md)

The experimental movement build adds three distinct swap styles:

| Slice Exchange | Pixel Transfer | Soft Phase |
| --- | --- | --- |
| ![Alternating strips exchange columns](gifs/native-swap-slice-exchange.gif) | ![Pixel grains transfer between columns](gifs/native-swap-pixel-transfer.gif) | ![A soft wave follows a column swap](gifs/native-swap-soft-phase.gif) |

Interrupted swaps retain their deformation and seed. Closing during an opening
continues the original trajectory while fading out, instead of starting a new
breakup. These continuity changes require the experimental compositor.

![An opening animation continues smoothly while its window closes](gifs/native-close-during-open.gif)

The same presets also support stock opening and closing:

| Slice Exchange | Pixel Transfer | Soft Phase |
| --- | --- | --- |
| ![Slice Exchange open and close](gifs/preset-slice-exchange.gif) | ![Pixel Transfer open and close](gifs/preset-pixel-transfer.gif) | ![Soft Phase open and close](gifs/preset-soft-phase.gif) |
| [Settings](../examples/slice-exchange.json) | [Settings](../examples/pixel-transfer.json) | [Settings](../examples/soft-phase.json) |

### Ink and signal distortion

Ink Spread and Ink Bloom create a turbulent spreading edge. Signal Glitch is
monochrome by default; Chromatic Glitch adds adjustable color separation.

| Ink Spread | Ink Bloom |
| --- | --- |
| ![Dark ink spreads through a window](gifs/preset-ink-spread.gif) | ![A pale ink reveal grows from an offset origin](gifs/preset-ink-bloom.gif) |
| **Signal Glitch** | **Chromatic Glitch** |
| ![Monochrome horizontal signal distortion](gifs/preset-signal-glitch.gif) | ![Signal distortion with color separation](gifs/preset-chromatic-glitch.gif) |


### Edge Ripple and Torsion Resize

Both modes have separate Subtle and Expressive profiles. They combine Balanced
opening/closing with resize on stock Niri. [Controls and JSON downloads](resize.md#edge-ripple-and-torsion-resize).

![Edge Ripple strength comparison](gifs/compare-edge-ripple-resize.gif)
![Torsion strength comparison](gifs/compare-torsion-resize.gif)

## Desktop motion packs

Gentle, Balanced and Playful coordinate window effects with stock workspace,
camera and overview springs. [Commands, native recordings and support](desktop-motion.md).

| Gentle window effects | Balanced window effects | Playful window effects |
| --- | --- | --- |
| ![Gentle window shader pairing](gifs/profile-gentle-motion.gif) | ![Balanced window shader pairing](gifs/profile-balanced-motion.gif) | ![Playful window shader pairing](gifs/profile-playful-motion.gif) |

## Coordinated action sets

[Fragments, Ribbons and Elastic Motion](action-sets.md) pair window effects with
stock desktop timing. Choose matching resize and native movement styles separately.

| Fragments Motion | Ribbons Motion | Elastic Motion |
| --- | --- | --- |
| ![Mixed fragment pairing](gifs/profile-fragments-motion.gif) | ![Wave and zipper pairing](gifs/profile-ribbons-motion.gif) | ![Spring and rubber-sheet pairing](gifs/profile-elastic-motion.gif) |
| [Resize preview](gifs/fragments-motion-resize.gif) | [Resize preview](gifs/ribbons-motion-resize.gif) | [Resize preview](gifs/elastic-motion-resize.gif) |
| [Native swap](gifs/native-swap-fragments-motion.gif) | [Native swap](gifs/native-swap-ribbons-motion.gif) | [Native swap](gifs/native-swap-elastic-motion.gif) |

[Base, resize-only and experimental settings](../examples/profiles/README.md#coordinated-action-sets).
