#!/usr/bin/env python3
"""Exercise genuine pointer grabs inside the owned, patched Niri compositor.

Uses synthetic clients and a private virtual pointer. Optional public recordings
show compositor-rendered motion at its actual speed, never browser simulations.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.movement import experiment
from lib.nested import NestedSession, encode_gif, record, save_clips, source_hashes, stop, wait_for
from lib.pointer import VirtualPointer, build_pointer, pointer_protocol
from lib.pointer_scene import (
    changed_pixels,
    click_check,
    client,
    config,
    geometry,
    place_floating,
    window,
)
from lib.pointer_scene import (
    grab as scene_grab,
)
from lib.pointer_wobble import PRESETS


class PointerSession(NestedSession):
    def launch(self, command, name, *, env=None, private_bus=False):
        if name == "niri":
            env = env | {"RUST_LOG": env["RUST_LOG"] + ",smithay::backend::renderer::gles=info"}
        return super().launch(command, name, env=env, private_bus=private_bus)

    def capture(self, name):
        # Compression can outlast Gentle's short release tail. PPM preserves
        # the same native pixels without placing PNG encoding on that path.
        destination = self.root / f"{name}.ppm"
        started = time.monotonic()
        subprocess.run(
            ["grim", "-t", "ppm", "-o", "winit", str(destination)],
            env=self.env,
            check=True,
            timeout=10,
        )
        if not hasattr(self, "capture_timings"):
            self.capture_timings = []
        self.capture_timings.append(
            {"sample": name, "capture_ms": (time.monotonic() - started) * 1000}
        )
        return destination


def grab(session, pointer, window_id):
    # Keep the owned outer winit window visible for each gesture. Occlusion can
    # stall host frame callbacks and dispatch long enough to miss a release tail.
    session.focus()
    return scene_grab(session, pointer, window_id)


def exercise(name, protocol, *, capture=False):
    binary, build, _ = experiment(pointer_wobble=True)
    preset = PRESETS[name]
    wobble = preset.wobble
    # Cloth keeps rippling longer; every release has ended after two seconds.
    rest = 2.1 if wobble.sheet else 0.75
    with PointerSession(config(wobble), binary=binary, width=1280, height=800) as session:
        capabilities = json.loads(session.msg("-j", "niri-fx-pointer-capabilities"))[
            "NiriFxPointerCapabilities"
        ]
        assert capabilities["pointer_wobble"] == 3
        assert capabilities["renderer_verified"]
        assert capabilities["configured"]
        assert capabilities["enabled"]
        helper = build_pointer(session.root / "pointer", protocol)
        _, primary = client(session, preset.name, "#b7e8db")
        place_floating(session, primary)
        checks = []
        with VirtualPointer(session, helper) as pointer:
            click_check(session, pointer, primary, 1)
            initial = geometry(session, primary)
            initial_pointer = (round(initial[0] + initial[2] / 2), round(initial[1] + 52))
            pointer.move(*initial_pointer)
            time.sleep(0.05)
            cycle_before = session.capture("cycle-before")
            recorder, video = record(session, "pointer-" + name, fps=50)
            time.sleep(0.35)
            capture_started = time.monotonic()
            start = grab(session, pointer, primary)
            right = (start[0] + 330, start[1] + 130)
            left = (start[0] + 80, start[1] + 35)
            end = (start[0] + 310, start[1] + 60)
            # A clear final flick leaves an observable release even on a 60 Hz
            # nested host. The settings and playback speed remain unchanged.
            pointer.path((start, right, left, end), 1.05, synchronize=False)
            pointer.release()
            released = session.capture("released")
            time.sleep(0.75)
            settled = session.capture("released-settled")
            time.sleep(0.25)
            capture_ended = time.monotonic()
            frame_timings = [
                sample
                for sample in json.loads(session.msg("-j", "niri-fx-frame-timings"))[
                    "NiriFxFrameTimings"
                ]
                if int(capture_started * 1e9) <= sample["timestamp_ns"] <= int(capture_ended * 1e9)
            ]
            assert len(frame_timings) > 20
            assert all(sample["source"] == "winit-submit" for sample in frame_timings)
            result = geometry(session, primary)

            # Return with real input so the public loop begins and ends on the
            # same settled frame. The first release remains captured separately
            # above; no reversed footage, retiming, or synthetic endpoint reset.
            returning = grab(session, pointer, primary)
            pointer.path((returning, initial_pointer), 0.55, synchronize=False)
            pointer.release()
            time.sleep(rest)
            cycle_after = session.capture("cycle-after")
            time.sleep(0.15)
            stop(recorder, signal.SIGINT)

            assert max(abs(result[i] - initial[i] - (end[i] - start[i])) for i in (0, 1)) < 3
            assert result[2:] == initial[2:]
            # The endpoint is static while the spring settles. This checks that
            # the native rendered surface continues changing after release.
            release_pixels = changed_pixels(released, settled)
            assert release_pixels > 30, ("No visible release deformation", release_pixels)
            checks.append(
                {
                    "case": "floating-reversals-release",
                    "changed_pixels": release_pixels,
                    "geometry": result,
                }
            )
            assert geometry(session, primary) == initial
            cycle_pixels = changed_pixels(cycle_before, cycle_after)
            assert cycle_pixels < 30, ("Loop did not reconstruct its initial surface", cycle_pixels)
            checks.append(
                {"case": "floating-round-trip", "changed_pixels": cycle_pixels, "geometry": initial}
            )
            click_check(session, pointer, primary, 2)

            # An idle held grab must settle without receiving fresh pointer deltas.
            start = grab(session, pointer, primary)
            end = (start[0] - 120, start[1] + 30)
            pointer.path((start, end), 0.2)
            active = session.capture("held-active")
            time.sleep(max(1.0, rest))
            idle = session.capture("held-idle")
            time.sleep(0.3)
            quiet = session.capture("held-quiet")
            assert changed_pixels(active, idle) > 30
            assert changed_pixels(idle, quiet) < 30
            pointer.release()
            checks.append({"case": "idle-held-grab-settles"})

            # Regrab the same surface while the previous release still has momentum.
            start = grab(session, pointer, primary)
            end = (start[0] + 60, start[1] - 50)
            pointer.path((start, end), 0.25)
            pointer.release()
            start = grab(session, pointer, primary)
            pointer.path((start, (start[0] - 60, start[1] + 50)), 0.25)
            pointer.release()
            time.sleep(1.1)
            click_check(session, pointer, primary, 3)
            checks.append({"case": "release-regrab-input"})

            _, secondary = client(session, "Companion", "#d6c5ef")
            session.msg("action", "move-window-to-tiling", "--id", str(primary))
            time.sleep(1)
            ids = {primary, secondary}
            start = grab(session, pointer, primary)
            # Pinned Niri detaches tiled grabs after 256 logical pixels. An
            # excursion below that threshold tests its initial rubberband only.
            direction = -1 if start[0] > session.width / 2 else 1
            excursion = (start[0] + direction * 340, start[1] + 90)
            # A horizontal titlebar gesture intentionally scrolls Niri's
            # viewport. Begin vertically to request its native window move.
            pointer.path((start, (start[0], start[1] + 30), excursion), 0.45)
            assert window(session, primary)["layout"]["pos_in_scrolling_layout"] is None
            session.capture("tiled-detached")
            pointer.path((excursion, start), 0.4)
            pointer.release()
            time.sleep(1.2)
            assert {w["id"] for w in session.windows()} == ids
            assert not any(w["is_floating"] for w in session.windows())
            click_check(session, pointer, primary, 4)
            checks.append({"case": "tiled-drag-layout-input"})

            # Contract 2 separates timed movement Off from direct pointer input.
            place_floating(session, primary)
            start = grab(session, pointer, primary)
            end = (start[0] + 30, start[1] + 15)
            pointer.path((start, end), 0.2)
            session.reload(config(wobble, movement_off=True))
            independent = json.loads(session.msg("-j", "niri-fx-pointer-capabilities"))[
                "NiriFxPointerCapabilities"
            ]
            assert independent["enabled"]
            # Release already confirms dispatch of preceding motion; a second
            # barrier would consume more of the short deformation tail.
            pointer.path((end, (end[0] + 90, end[1] - 20)), 0.15, synchronize=False)
            released_at = time.monotonic()
            pointer.release()
            active = session.capture("timed-off-pointer-active")
            release_sample_ms = (time.monotonic() - released_at) * 1000
            assert release_sample_ms < 200, ("Release sample missed its window", release_sample_ms)
            time.sleep(1.2)
            settled = session.capture("timed-off-pointer-settled")
            assert changed_pixels(active, settled) > 30
            assert {w["id"] for w in session.windows()} == ids
            checks.append(
                {
                    "case": "timed-movement-off-preserves-pointer-during-grab",
                    "release_sample_ms": release_sample_ms,
                }
            )
            session.reload(config(wobble))

            # Reload each supported disable path while a live grab owns the tile.
            for label, disabled in (
                ("omitted", config(None)),
                ("strength-zero", config(replace(wobble, strength=0))),
                ("animations-off", config(wobble, global_off=True)),
            ):
                start = grab(session, pointer, primary)
                pointer.path((start, (start[0] + 30, start[1] + 15)), 0.2)
                session.reload(disabled)
                disabled_capabilities = json.loads(
                    session.msg("-j", "niri-fx-pointer-capabilities")
                )["NiriFxPointerCapabilities"]
                assert not disabled_capabilities["enabled"]
                pointer.release()
                time.sleep(0.6)
                assert {w["id"] for w in session.windows()} == ids
                session.check_render_log()
                checks.append({"case": "disable-during-grab", "mode": label})
                session.reload(config(wobble))

            # Client destruction cancels the grab; input must still reach a survivor.
            start = grab(session, pointer, primary)
            pointer.path((start, (start[0] + 60, start[1] + 30)), 0.25)
            session.msg("action", "close-window", "--id", str(primary))
            time.sleep(0.1)
            pointer.release()
            wait_for(
                lambda: [w["id"] for w in session.windows()] == [secondary], "closed grabbed client"
            )
            time.sleep(0.5)
            click_check(session, pointer, secondary, 1)
            checks.append({"case": "close-cancels-grab-survivor-input"})
            session.check_render_log()
            renderer = re.search(
                r'GL Renderer: "([^"\n]+)"', (session.root / "niri.log").read_text()
            )
            assert renderer is not None, "Native renderer identity was not recorded"
            renderer = renderer[1]
            evidence = {
                "preset": name,
                "wobble": wobble.settings(),
                "capabilities": capabilities,
                "checks": checks,
                "pointer_acknowledgements": pointer.timings,
                "native_frame_timings": frame_timings,
                "capture_timings": session.capture_timings,
                "renderer": renderer,
                "software_rendering_requested": os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1",
                "native_frame_timing_scope": "First outward drag, reversals and release settle; excludes return drag. Nested winit submission timestamps include idle holds and recording load, not physical scanout.",
                "timing_scope": "Motion measures local Wayland socket flush acknowledgement; button and sync commands measure server-roundtrip acknowledgement. Native paths include an ordered dispatch barrier before assertions. Neither measures input-to-photon latency.",
                "revision": build["revision"],
                "patch_sha256": build["patch_sha256"],
                "pointer_patch_sha256": build["pointer_patch_sha256"],
                "recorded_workload": "Floating drag with two direction reversals and a final flick, first release settle, genuine return drag and settled endpoint; input counter unchanged.",
            }
            (session.root / "checks.json").write_text(json.dumps(evidence, indent=2) + "\n")
            if capture:
                dest = ROOT / "docs/gifs" / f"native-pointer-{name}.gif"
                encode_gif(video, dest, width=800, fps=50, colors=64)
                save_clips(
                    [
                        {
                            "name": f"native-pointer-{name}",
                            "file": str(dest.relative_to(ROOT)),
                            "title": f"{preset.name} pointer drag",
                            "mode": "pointer",
                            "pointer_preset": name,
                            "config_source": f"examples/experimental/pointer-wobble-{name}.kdl",
                            "pointer_wobble": wobble.settings(),
                            "workload": "Floating drag, reversals, final flick, release settle, return drag and settled loop endpoint",
                            "bytes": dest.stat().st_size,
                            "fps": 50,
                            "width": 800,
                            "colors": 64,
                            "backend": "pinned patched Niri nested winit; virtual pointer and synthetic client",
                            "renderer": renderer,
                            "software_rendering_requested": evidence[
                                "software_rendering_requested"
                            ],
                            "revision": build["revision"],
                            "patch_sha256": build["patch_sha256"],
                            "pointer_patch_sha256": build["pointer_patch_sha256"],
                            "sources": source_hashes(
                                "scripts/fixtures/pointer-card.qml",
                                "scripts/fixtures/pointer.c",
                                "scripts/lib/pointer.py",
                                "scripts/lib/pointer_wobble.py",
                                "scripts/lib/pointer_scene.py",
                                "niri_fx/pointer.py",
                                "scripts/test-pointer-wobble.py",
                                f"examples/experimental/pointer-wobble-{name}.kdl",
                            ),
                            "checks": [check["case"] for check in checks],
                        }
                    ]
                )
        print(f"PASS pointer {name}; evidence: {session.root}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pointer-protocol",
        type=Path,
        help="Override installed or build-cached wlr virtual pointer protocol XML",
    )
    parser.add_argument("--preset", choices=PRESETS, default="rubber-sheet")
    parser.add_argument("--all", action="store_true", help="Exercise all three pointer styles")
    parser.add_argument("--record", action="store_true", help="Publish checked native pointer GIFs")
    args = parser.parse_args()
    try:
        protocol = pointer_protocol(args.pointer_protocol)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    for name in PRESETS if args.all else (args.preset,):
        exercise(name, protocol, capture=args.record)


if __name__ == "__main__":
    main()
