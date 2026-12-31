# Roadmap

What is still open. Finished work is in the [changelog](CHANGELOG.md). There are no dates.
To suggest something, [open an issue](https://github.com/jturbide/niri-fx/issues).

## Next

- [ ] Try the packaged NiriFX session as a real login, using the
      [checklist](docs/session.md#check-it-before-daily-use), and publish the hardware and
      results.
- [ ] Test updates between published session packages, and going back.
- [ ] Reconnect shared settings after recovery when the version that owned them is missing.
- [ ] Make native recordings detect renderer errors, and record the Niri 26.04 clips again on
      26.12.

## Session reliability

- [ ] Several monitors with different scales, and unplugging one.
- [ ] Capture privacy and screen sharing through PipeWire, with popups and blur.
- [ ] Suspend, resume and graphics resets.
- [ ] Unplugging a pointer during a drag.
- [ ] The old image that the nested capture test still sees, also with unmodified Niri.

## Effects

- [ ] Tune the individual pieces of continuous fragments by hand.
- [ ] Try other piece shapes and mouse resizing with continuous fragments.
- [ ] Import one simple SVG outline as a piece shape.
- [ ] Animate workspace changes with shaders, including reversed gestures.
- [ ] Give windows depth as the view scrolls.
- [ ] Look at fullscreen and overview transitions.
- [ ] Let the maximize wobble reach past the window edges, as Compiz did.

## Performance

- [ ] Measure more integrated GPUs, resolutions and refresh rates.
- [ ] Measure real display timing and input delay.
- [ ] Test several effects at once, with fractional scaling.
- [ ] Add quality options only where measurements show they help.

## Shells and tools

- [ ] Test the Quickshell and GTK pickers inside complete shells.
- [ ] Check that shell updates keep NiriFX settings and leave shell sources unchanged.
- [ ] Consider an MCP server if an agent needs NiriFX without a terminal.

## 1.0

- [ ] Meet the [1.0 criteria](docs/development/releasing.md#before-10).
