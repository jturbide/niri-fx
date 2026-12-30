#!/usr/bin/env python3
"""Run a nested compositor check or demo without a Niri desktop.

The nested tools size and focus their own window through a parent Niri. This
starts that parent, either on an isolated headless Sway output (default) or as a
window on the current Wayland desktop, and then runs the command inside it:

    python3 scripts/run-nested.py -- python3 scripts/test-native-swap.py
    python3 scripts/run-nested.py --window -- python3 scripts/fragment-demo.py

The user's compositor, configuration and shell are never contacted in headless
mode. Software rendering is enough for functional checks, not for frame timing.
"""

import argparse
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.native_selection import OVERRIDES, explicit_manifest

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1440, 1000  # The largest nested test window. Smaller outputs render faster.
SWAY_CONFIG = f"""xwayland disable
default_border none
focus_follows_mouse no
output * mode --custom {WIDTH}x{HEIGHT} scale 1
"""
NIRI_CONFIG = """hotkey-overlay { skip-at-startup; }
prefer-no-csd
animations { off; }
"""
# Sockets of the user's session must not reach the isolated parents.
SESSION_VARIABLES = (
    "DISPLAY",
    "I3SOCK",
    "NIRI_SOCKET",
    "NOTIFY_SOCKET",
    "SWAYSOCK",
    "WAYLAND_DISPLAY",
    "WAYLAND_SOCKET",
)


def parent_binary(requested=None):
    """Use an explicit binary, the selected candidate or an installed Niri."""
    if requested is not None:
        path = Path(requested).expanduser().absolute()
        if not (path.is_file() and os.access(path, os.X_OK)):
            raise RuntimeError(f"Parent Niri is not executable: {path}")
        return path
    for variant, name in OVERRIDES.items():
        if name in os.environ:
            return explicit_manifest(variant, repository=ROOT)[0]
    installed = shutil.which("niri")
    if installed is None:
        names = ", ".join(OVERRIDES.values())
        raise RuntimeError(f"No parent Niri. Set one of {names}, or pass --parent-niri PATH.")
    return Path(installed)


@contextmanager
def owned(command, environment, log):
    """Start one process group and always stop it, with output kept in a log."""
    with log.open("w") as stream:
        process = subprocess.Popen(
            command, env=environment, stdout=stream, stderr=stream, start_new_session=True
        )
    try:
        yield process
    finally:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)


def await_ready(process, probe, log, description, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            break
        if result := probe():
            return result
        time.sleep(0.05)
    detail = log.read_text(errors="replace")[-2000:]
    raise RuntimeError(f"{description} did not start:\n{detail}")


@contextmanager
def headless_display(root, environment):
    executable = shutil.which("sway", path=environment.get("PATH"))
    if executable is None:
        raise RuntimeError("Install sway for headless checks, or use --window on a desktop.")
    config, log = root / "sway.conf", root / "sway.log"
    config.write_text(SWAY_CONFIG)
    env = environment | {"WLR_BACKENDS": "headless", "WLR_LIBINPUT_NO_DEVICES": "1"}
    runtime = Path(environment["XDG_RUNTIME_DIR"])

    def display():
        return next(
            (
                path.name
                for path in sorted(runtime.iterdir())
                if re.fullmatch(r"wayland-\d+", path.name) and path.is_socket()
            ),
            None,
        )

    # Sway refuses proprietary NVIDIA drivers without this flag.
    with owned([executable, "--unsupported-gpu", "-c", str(config)], env, log) as process:
        yield await_ready(process, display, log, "Isolated Sway")


@contextmanager
def parent_niri(root, environment, binary):
    config, log = root / "niri.kdl", root / "niri.log"
    config.write_text(NIRI_CONFIG)
    env = environment | {"RUST_LOG": "warn,niri=info", "NIRI_DISABLE_SYSTEM_MANAGER_NOTIFY": "1"}

    def sockets():
        text = log.read_text(errors="replace")
        ipc = re.search(r"IPC listening on: (\S+)", text)
        display = re.search(r"listening on Wayland socket: (\S+)", text)
        return {"NIRI_SOCKET": ipc[1], "WAYLAND_DISPLAY": display[1]} if ipc and display else None

    with owned([str(binary), "-c", str(config)], env, log) as process:
        yield await_ready(process, sockets, log, "Parent Niri")


def run(command, *, binary, window=False):
    base = {key: value for key, value in os.environ.items() if key not in SESSION_VARIABLES}
    # Colour escapes would hide log levels from the nested error checks.
    base["NO_COLOR"] = "1"
    with tempfile.TemporaryDirectory(prefix="nirifx-parent-") as directory:
        root = Path(directory)
        # The nested tools call the parent as "niri".
        tools = root / "bin"
        tools.mkdir()
        (tools / "niri").symlink_to(binary)
        if window:
            display = os.environ.get("WAYLAND_DISPLAY")
            if not display or not os.environ.get("XDG_RUNTIME_DIR"):
                raise RuntimeError("--window requires a running Wayland desktop")
            with parent_niri(root, base | {"WAYLAND_DISPLAY": display}, binary) as sockets:
                return execute(command, base | sockets, tools)
        runtime = root / "runtime"
        runtime.mkdir(mode=0o700)
        base["XDG_RUNTIME_DIR"] = str(runtime)
        base.pop("DBUS_SESSION_BUS_ADDRESS", None)
        with (
            headless_display(root, base) as display,
            parent_niri(root, base | {"WAYLAND_DISPLAY": display}, binary) as sockets,
        ):
            return execute(command, base | sockets, tools)


def execute(command, environment, tools):
    path = str(tools) + os.pathsep + environment.get("PATH", os.defpath)
    return subprocess.run(command, env=environment | {"PATH": path}, check=False).returncode


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--window", action="store_true", help="Open on the current Wayland desktop instead"
    )
    parser.add_argument("--parent-niri", type=Path, help="Niri executable used as the parent")
    parser.add_argument("command", nargs=argparse.REMAINDER, metavar="-- COMMAND")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("Supply the check to run after --")
    # Stop the owned compositors when a CI job or caller terminates this script.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        return run(command, binary=parent_binary(args.parent_niri), window=args.window)
    except (OSError, RuntimeError) as error:
        print(f"run-nested: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
