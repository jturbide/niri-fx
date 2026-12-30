"""Keep the display-independent nested runner isolated, and its log checks exact."""

import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from lib.fragment import FragmentSession  # noqa: E402

spec = importlib.util.spec_from_file_location("run_nested", ROOT / "scripts/run-nested.py")
run_nested = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_nested)

FAKE_SWAY = """#!/usr/bin/env python3
import json, os, socket, sys, time
runtime = os.environ["XDG_RUNTIME_DIR"]
listener = socket.socket(socket.AF_UNIX)
listener.bind(os.path.join(runtime, "wayland-7"))
json.dump(dict(os.environ), open(os.environ["REPORT"] + ".sway", "w"))
time.sleep(60)
"""
FAKE_NIRI = """#!/usr/bin/env python3
import json, os, time
json.dump(dict(os.environ), open(os.environ["REPORT"] + ".niri", "w"))
print("INFO niri: listening on Wayland socket: wayland-8", flush=True)
print("INFO niri: IPC listening on: /run/owned.sock", flush=True)
time.sleep(60)
"""


def executable(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


class RunNestedTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.niri = executable(self.root / "candidate", FAKE_NIRI)
        self.report = self.root / "report"
        self.environment = {
            "PATH": f"{self.root}{os.pathsep}{os.environ['PATH']}",
            "REPORT": str(self.report),
            "WAYLAND_DISPLAY": "wayland-1",
            "NIRI_SOCKET": "/run/desktop.sock",
            "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/desktop-bus",
            "XDG_RUNTIME_DIR": "/run/desktop",
        }

    def run_command(self, code, **options):
        with mock.patch.dict(os.environ, self.environment, clear=True):
            return run_nested.run([sys.executable, "-c", code], binary=self.niri, **options)

    def environment_of(self, name):
        return json.loads(Path(f"{self.report}.{name}").read_text())

    def test_headless_command_sees_only_owned_sockets(self):
        executable(self.root / "sway", FAKE_SWAY)
        code = (
            "import json, os, shutil;"
            "json.dump(dict(os.environ, NIRI=os.path.realpath(shutil.which('niri'))),"
            " open(os.environ['REPORT'] + '.command', 'w')); raise SystemExit(3)"
        )
        self.assertEqual(self.run_command(code), 3)
        sway, niri, command = map(self.environment_of, ("sway", "niri", "command"))
        self.assertEqual(sway["WLR_BACKENDS"], "headless")
        self.assertEqual(niri["WAYLAND_DISPLAY"], "wayland-7")
        self.assertEqual(command["WAYLAND_DISPLAY"], "wayland-8")
        self.assertEqual(command["NIRI_SOCKET"], "/run/owned.sock")
        self.assertEqual(command["NIRI"], str(self.niri.resolve()))
        for environment in (sway, niri, command):
            self.assertNotIn("DBUS_SESSION_BUS_ADDRESS", environment)
            self.assertNotEqual(environment["XDG_RUNTIME_DIR"], "/run/desktop")
            self.assertNotEqual(environment.get("NIRI_SOCKET"), "/run/desktop.sock")
        # Both owned parents and their private runtime are gone afterwards.
        self.assertFalse(Path(command["XDG_RUNTIME_DIR"]).exists())

    def test_window_mode_uses_the_current_desktop(self):
        self.assertEqual(self.run_command("pass", window=True), 0)
        self.assertEqual(self.environment_of("niri")["WAYLAND_DISPLAY"], "wayland-1")
        del self.environment["WAYLAND_DISPLAY"]
        with self.assertRaisesRegex(RuntimeError, "running Wayland desktop"):
            self.run_command("pass", window=True)

    def test_failed_parent_reports_its_log(self):
        executable(self.root / "sway", "#!/bin/sh\necho no renderer; exit 1\n")
        with self.assertRaisesRegex(RuntimeError, "(?s)Isolated Sway did not start.*no renderer"):
            self.run_command("pass")

    def test_parent_binary_requires_an_executable(self):
        plain = self.root / "plain"
        plain.write_text("")
        with self.assertRaisesRegex(RuntimeError, "not executable"):
            run_nested.parent_binary(plain)
        self.assertEqual(run_nested.parent_binary(self.niri), self.niri)


class FragmentLogTests(unittest.TestCase):
    def test_only_error_records_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            session = object.__new__(FragmentSession)
            session.root = Path(directory)
            log = session.root / "niri.log"
            accepted = (
                "2026-10-03T12:00:00Z  WARN niri::dbus: error starting watcher (os error 2)\n"
                "2026-10-03T12:00:00Z ERROR smithay::backend::egl::ffi: [EGL] eglInitialize\n"
            )
            log.write_text(accepted)
            session.check_render_log()
            for failure in (
                "2026-10-03T12:00:01Z ERROR niri::render: failed\n",
                "\x1b[2m2026-10-03T12:00:01Z\x1b[0m \x1b[31mERROR\x1b[0m niri::render: failed\n",
                "thread 'main' panicked at render.rs:42\n",
                "2026-10-03T12:00:01Z  WARN niri: error compiling fragment shader\n",
            ):
                with self.subTest(failure=failure):
                    log.write_text(accepted + failure)
                    with self.assertRaisesRegex(RuntimeError, "Compositor reported errors"):
                        session.check_render_log()


if __name__ == "__main__":
    unittest.main()
