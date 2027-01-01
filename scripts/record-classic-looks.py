#!/usr/bin/env python3
"""Record the classic desktop looks with every action, in an owned NiriFX session."""

import argparse
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.fragment import FragmentSession, experiment
from lib.nested import encode_gif, record, save_clips, source_hashes, stop, wait_for
from lib.pointer import VirtualPointer, build_pointer, pointer_protocol

from niri_fx.action_sets import ACTION_SETS
from niri_fx.documents import load_document, parse_document
from niri_fx.effects import render_kdl

LOOKS = [name for name in ACTION_SETS if name.startswith("compiz-")]
SCENE = """
layout {
    gaps 40
    default-column-width { fixed 560; }
    center-focused-column "never"
    focus-ring { off; }
    border { off; }
    shadow { on; softness 34; spread 4; offset x=0 y=10; color "#0009"; }
    background-color "#7d8fc4"
}
prefer-no-csd
screenshot-path null
hotkey-overlay { skip-at-startup; }
window-rule {
    geometry-corner-radius 12
    clip-to-geometry true
    default-window-height { fixed 520; }
}
"""
WINDOWS = {"Travel journal": "#e0637a", "Field notes": "#3f9c8f"}
FIXTURE = "scripts/fixtures/classic-desk.qml"


def open_window(session, label):
    session.launch(
        ["qs", "-p", str(ROOT / FIXTURE)],
        label,
        env=session.env | {"NIRIFX_LABEL": label, "NIRIFX_COLOR": WINDOWS[label]},
        private_bus=True,
    )
    return wait_for(
        lambda: next((w["id"] for w in session.windows() if w["title"] == label), None), label
    )


def position(session, window):
    layout = next(w["layout"] for w in session.windows() if w["id"] == window)
    tile, inset = layout["tile_pos_in_workspace_view"], layout["window_offset_in_tile"]
    return tile[0] + inset[0], tile[1] + inset[1]


def width(session, window):
    return next(w["layout"]["window_size"][0] for w in session.windows() if w["id"] == window)


def drag(session, pointer, window):
    """One slow stretch, then a shake and a flick, all from the same held point."""
    x, y = position(session, window)
    start = round(x + 170), round(y + 18)
    points = [(start[0] + dx, start[1] + dy) for dx, dy in ((0, 0), (150, 40), (-190, 60))]
    pointer.move(*start)
    time.sleep(0.15)
    pointer.press()
    time.sleep(0.1)
    pointer.path(points[:2], 0.7, synchronize=False)
    pointer.path((points[1], points[2], points[1], points[2]), 0.75, synchronize=False)
    pointer.path((points[2], points[2]), 0.6, synchronize=False)
    pointer.path((points[2], points[0]), 0.2, synchronize=False)
    pointer.release()


def capture(name, binary, build, protocol):
    source = f"examples/profiles/{name}-native.json"
    profile = parse_document(load_document(ROOT / source))[2]
    config = SCENE + render_kdl(profile, movement=True, pointer=True, swap=True)
    with FragmentSession(config, binary=binary, width=1280, height=800) as session:

        def act(*arguments):
            session.msg("action", *arguments)

        helper = build_pointer(session.root / "pointer", protocol)
        with VirtualPointer(session, helper) as pointer:
            pointer.move(1270, 790)
            recorder, video = record(session, name, fps=50)
            time.sleep(0.4)
            first = open_window(session, "Travel journal")
            time.sleep(1.1)
            second = open_window(session, "Field notes")
            time.sleep(1.1)
            before = position(session, first), position(session, second)
            act("swap-window-left")
            time.sleep(1)
            assert (position(session, second), position(session, first)) == before
            act("close-window", "--id", str(second))
            time.sleep(1.4)
            before = width(session, first)
            act("maximize-column")
            time.sleep(1.2)
            assert width(session, first) > before + 300
            act("maximize-column")
            time.sleep(1.1)
            assert width(session, first) == before
            act("move-window-to-floating", "--id", str(first))
            act("set-window-height", "400", "--id", str(first))
            act("move-floating-window", "--x", "380", "--y", "150", "--id", str(first))
            time.sleep(1.1)
            drag(session, pointer, first)
            time.sleep(1.2)
            act("close-window", "--id", str(first))
            time.sleep(1.6)
            stop(recorder, signal.SIGINT)
            assert not session.windows()
        session.check_render_log()
        dest = ROOT / f"docs/gifs/native-{name}.gif"
        encode_gif(video, dest, width=600, fps=25, colors=128)
        save_clips(
            [
                {
                    "name": dest.stem,
                    "file": str(dest.relative_to(ROOT)),
                    "source": source,
                    "mode": "effect",
                    "bytes": dest.stat().st_size,
                    "fps": 25,
                    "width": 600,
                    "colors": 128,
                    "backend": "pinned patched Niri nested winit; virtual pointer and synthetic clients",
                    "revision": build["revision"],
                    "patch_sha256": build["patch_sha256"],
                    "pointer_patch_sha256": build["pointer_patch_sha256"],
                    "sources": source_hashes(source, FIXTURE, "scripts/record-classic-looks.py"),
                    "checks": [
                        "swapped positions",
                        "maximize and restore",
                        "drag and release",
                        "shader render log",
                    ],
                }
            ]
        )
        print(f"PASS {name}: {dest.stat().st_size} bytes; evidence: {session.root}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--look", choices=LOOKS, help="Record one look instead of all")
    arguments = parser.parse_args()
    binary, build = experiment()
    protocol = pointer_protocol(None)
    for name in [arguments.look] if arguments.look else LOOKS:
        capture(name, binary, build, protocol)


if __name__ == "__main__":
    main()
