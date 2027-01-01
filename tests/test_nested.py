"""Keep native acceptance failures tied to actual compositor error records."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("nested", ROOT / "scripts/lib/nested.py")
nested = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nested)


class NativeLogTests(unittest.TestCase):
    def test_warning_module_names_do_not_hide_real_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            session = object.__new__(nested.NestedSession)
            session.root = Path(directory)
            log = session.root / "niri.log"
            warning = "2026-10-03T12:00:00Z WARN smithay::backend::egl::error: EGL warning\n"
            log.write_text(warning)
            session.check_render_log()
            for failure in (
                "2026-10-03T12:00:01Z ERROR niri::render: failed\n",
                "thread 'main' panicked at render.rs:42\n",
                "error compiling fragment shader\n",
                "error linking shader program\n",
            ):
                with self.subTest(failure=failure):
                    log.write_text(warning + failure)
                    with self.assertRaisesRegex(RuntimeError, "Compositor reported errors"):
                        session.check_render_log()

    def test_colored_warning_passes_but_colored_error_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            session = object.__new__(nested.NestedSession)
            session.root = Path(directory)
            log = session.root / "niri.log"
            prefix = "\x1b[2m2026-10-07T12:00:00Z\x1b[0m "
            warning = (
                prefix + "\x1b[33m WARN\x1b[0m "
                "\x1b[2msmithay::backend::egl::error\x1b[0m: EGL warning\n"
            )
            log.write_text(warning)
            session.check_render_log()
            log.write_text(
                warning + prefix + "\x1b[31mERROR\x1b[0m "
                "\x1b[2msmithay::backend::egl::ffi\x1b[0m: EGL_BAD_ALLOC\n"
            )
            with self.assertRaisesRegex(RuntimeError, "Compositor reported errors"):
                session.check_render_log()
