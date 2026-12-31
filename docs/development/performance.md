# Performance

Two different things can be measured: the time a graphics card needs to draw an effect, and
the timing of frames in Niri. Neither tells you the input delay on a real monitor, which
has not been measured.

## Results

**Integrated GPU.** A 60 Hz display leaves 16.7 ms per frame. On an AMD Radeon 610M at
1080p with an 1840×1000 window, the slowest frame of all 117 presets fits. The highest are
Core Detonation at 16.5 ms, Checker Scatter at 16.0 ms, Tidal Fragments and Chaotic
Confetti at 15.9 ms, and Triangle Shatter at 15.5 ms. Shattered Glass peaks at 14.7 ms and
the other material effects at about 10 ms or less. At 1440p, Shattered Glass peaked at
27 ms when last measured, for 0.26. This was a browser test of drawing time for one closing
window, so Niri's own work comes on top.

The classic desktop presets added in 0.28 peak at 14.7 ms for Leaf Spread, 8.4 ms for Block
Burst and about 7 ms or less for the rest, measured the same way at 1080p.

The families added in 0.27 were also measured at 2560×1440 with a 1600×1000 window (slowest
frame): Paper folding 6.5 ms, Lightning 13.3 ms, Butterflies 13.4 ms and Portal 14.2 ms.

The families added in 0.26, measured the same way with a window that nearly fills a
2560×1440 display (slowest frame): Fabric 6.2 ms, Sand 8.9 ms, Ice 12.4 ms and Smoke
13.4 ms. With a 2000×1200 window on that display, **Drawing detail: Lighter** took the
slowest frame of Mixed Confetti from 27 to 12 ms, Triangle Shatter from 25 to 14 ms and
Shuffled Slats from 24 to 16 ms.

**Discrete GPU.** The table shows how long an NVIDIA RTX 4070 Ti needs to draw one window,
in milliseconds, 95th percentile. The window covers 60% of the width and 50% of the
height of the display.

| Effect | 1080p | 4K |
| --- | ---: | ---: |
| Spring Wobble | 0.09 | 0.34 |
| Shockwave | 0.10 | 0.44 |
| Vortex Fold | 0.11 | 0.45 |
| Balanced (squares) | 0.24 | 0.80 |
| Hex Swarm | 0.28 | 0.95 |
| Triangle Shatter | 0.63 | 1.89 |
| Mixed Confetti | 1.34 | 4.48 |

These were measured in October 2026, in Chromium. Several of these presets were refined in
0.25 and have not been measured again on this card. The raw samples are in
[`docs/benchmarks`](../benchmarks), and the
[0.25.1 page](https://github.com/jturbide/niri-fx/blob/v0.25.1/docs/performance.md) has
every table, with the optimizations they compare.

**Continuous fragments** also use the processor. On a Ryzen 9 7950X, updating 800 pieces
takes about 0.24 ms per frame and 4096 pieces about 1.3 ms.

## What makes an effect slower

- Larger windows and higher resolutions.
- Several windows animating at once.
- Waves, unequal piece sizes, long thin pieces and staged release. They force the shader to
  search more neighboring cells for each pixel. A lower piece count alone may not help.

## Measure your GPU

This needs Node 22 or newer and Chromium with hardware acceleration. It draws synthetic
windows in a temporary browser profile and does not capture your desktop.

```sh
node scripts/benchmark-gpu.mjs --output=/tmp/nirifx-gpu.json \
  --presets=balanced,shattered-glass --sizes=1920x1080,3840x2160 --samples=120
```

| Option | Meaning |
| --- | --- |
| `--draws=1,2,4` | Draw several windows per sample |
| `--action=movement` | Measure the move shader |
| `--resize-profiles=ripple-resize` | Measure resize profiles from `examples/profiles` instead of presets |

It exits with 2 if the GPU has no timer support. It never falls back to processor timing.

## Measure frames in Niri

```sh
NIRIFX_MOVEMENT_MANIFEST=/path/to/manifest.json \
  python3 scripts/measure-native-movement.py --output /tmp/nirifx-frames.json
```

This opens a nested [session build](compositor.md#build-and-test) and swaps windows six
times. Add `--running --movement-binary /path/to/niri` to read the last 512 frames of a
running NiriFX session instead. Nested timings depend on the outer compositor. Only samples
with the `VSYNC`, `HW_CLOCK` and `HW_COMPLETION` flags are real display timings.

When you publish a result, include the GPU, driver, window size, scale and command.
