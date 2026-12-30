import json
import os
import socket
import sys
import tempfile
import time
import unittest
from argparse import Namespace
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

from helpers import shell_registry

from niri_fx.catalog import FIRST_LOOK, documents
from niri_fx.documents import effect_document
from niri_fx.effects import PRESETS
from niri_fx.profiles import Profile
from niri_fx.studio import connection_owner, make_server, valid_save_request


class RequestTests(unittest.TestCase):
    def test_foreign_origins_hosts_and_missing_tokens_rejected(self):
        origin, token = "http://127.0.0.1:12345", "session-token"
        good = {
            "Host": "127.0.0.1:12345",
            "Origin": origin,
            "Content-Type": "application/json",
            "X-NiriFX-Token": token,
        }
        self.assertTrue(valid_save_request(good, origin, token))
        for key, value in (
            ("Host", "attacker.example:12345"),
            ("Origin", "https://example.com"),
            ("Origin", "null"),
            ("Content-Type", "text/plain"),
            ("X-NiriFX-Token", ""),
            ("X-NiriFX-Token", "é"),
        ):
            with self.subTest(key=key, value=value):
                self.assertFalse(valid_save_request(dict(good, **{key: value}), origin, token))


class ConnectionOwnerTests(unittest.TestCase):
    def test_reads_the_client_socket_owner(self):
        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]
            with socket.create_connection(("127.0.0.1", port)) as client:
                self.assertEqual(connection_owner(client.getsockname()[1], port), os.getuid())
                # The server's own end must not stand in for an unknown client.
                self.assertIsNone(connection_owner(port, port))

    def test_mapped_addresses_and_closed_sockets(self):
        if sys.byteorder != "little":
            self.skipTest("Fixture uses little-endian kernel addresses")
        header = "sl local_address rem_address st tx_queue rx_queue tr tm->when retrnsmt uid\n"
        row = "0: {0}0100007F:{1} {0}0100007F:1F90 {2} 0:0 0:0 0 {3} 0 1\n"
        with tempfile.TemporaryDirectory() as directory:
            table = Path(directory) / "tcp6"
            table.write_text(
                header
                + row.format("0000000000000000FFFF0000", "C350", "01", 1234)
                + row.format("", "C351", "06", 0)
            )
            tables = [Path(directory) / "missing", table]
            self.assertEqual(connection_owner(0xC350, 8080, tables), 1234)
            self.assertIsNone(connection_owner(0xC351, 8080, tables))


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.registry = Path(self.directory.name) / "presets.json"
        config = Path(self.directory.name) / "niri/config.kdl"
        config.parent.mkdir()
        config.write_text("animations {}\n")
        args = self.args = Namespace(
            # These HTTP contracts own a temporary standalone configuration;
            # the desktop running the suite must not select a managed adapter.
            target="standalone",
            port=0,
            preset="earth",
            base="auto",
            registry=self.registry,
            inir_root="unused",
            config=config,
        )
        self.server = make_server(args, PRESETS["earth"])
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.token = parse_qs(urlsplit(self.server.session_url).query)["token"][0]
        probe = patch(
            "niri_fx.studio.pointer_capability",
            return_value={"activation_ready": False, "status": "unknown", "detail": "Offline"},
        )
        self.pointer = probe.start()
        self.addCleanup(probe.stop)
        movement = patch(
            "niri_fx.studio.movement_capability", return_value={"activation_ready": False}
        )
        movement.start()
        self.addCleanup(movement.stop)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.directory.cleanup()

    def request(self, document, **overrides):
        headers = {
            "Content-Type": "application/json",
            "Origin": self.server.origin,
            "X-NiriFX-Token": self.token,
        }
        headers.update(overrides)
        return Request(
            self.server.origin + "/save", json.dumps(document).encode(), headers, method="POST"
        )

    def test_other_users_are_refused_even_with_the_session_url(self):
        with (
            patch("niri_fx.studio.connection_owner", return_value=os.geteuid() + 1),
            self.assertRaises(OSError),
        ):
            urlopen(self.server.session_url, timeout=5)

    def test_silent_connection_does_not_delay_other_requests(self):
        with socket.create_connection(("127.0.0.1", self.server.server_port)):
            started = time.monotonic()
            with urlopen(f"{self.server.origin}/ping?token={self.token}", timeout=5) as response:
                self.assertTrue(json.load(response)["ok"])
            self.assertLess(time.monotonic() - started, 4)

    def test_requests_are_handled_one_at_a_time(self):
        active, overlap = [], []

        def listing(_library):
            overlap.append(len(active))
            active.append(1)
            time.sleep(0.05)
            active.pop()
            return {}

        def fetch():
            url = f"{self.server.origin}/library?token={self.token}"
            with urlopen(url, timeout=5) as response:
                response.read()

        with patch("niri_fx.studio.Library.listing", listing):
            threads = [Thread(target=fetch) for _ in range(4)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        self.assertEqual(overlap, [0, 0, 0, 0])

    def test_session_page_and_actual_named_preset_save(self):
        with urlopen(self.server.session_url, timeout=5) as response:
            html = response.read().decode()
            self.assertIn("NiriFX Studio", html)
            self.assertNotIn("@EFFECT_JSON@", html)
            self.assertIn('"save_target": "standalone"', html)
            self.assertIn('"target_supported": true', html)
            self.assertIn('"activation_ready": false', html)
        with patch("niri_fx.studio.read_shell_presets", return_value=shell_registry()):
            document = {
                "schema": 3,
                "name": "My Meteor",
                "effect": {"gravity": "down", "particles": 500, "rotation": "random"},
            }
            with urlopen(self.request(document), timeout=5) as response:
                saved = json.load(response)
        self.assertEqual(saved["id"], "niri-fx-custom-my-meteor")
        registered = json.loads(self.registry.read_text())["presets"][0]
        self.assertEqual(registered["effect"]["particles"], 500)
        self.assertEqual(
            registered["types"]["workspace-switch"],
            shell_registry()["presets"][0]["types"]["workspace-switch"],
        )
        self.assertEqual(list(Path(self.directory.name).glob("*.kdl")), [])

    def test_default_launch_opens_on_a_gallery_look(self):
        def catalog():
            with urlopen(self.server.session_url, timeout=5) as response:
                html = response.read().decode()
            data = html.split('id="effect-catalog" type="application/json">', 1)[1]
            return json.loads(data.split("</script>", 1)[0])

        self.assertIsNone(catalog()["profile"], "A supplied effect stays selected")
        with patch.object(self.args, "native_document", False, create=True):
            page = catalog()
        self.assertEqual(page["profile"], documents()[FIRST_LOOK])
        self.assertIs(page["connection"]["movement_ready"], False)

    def test_page_refreshes_pointer_status_without_changing_configuration(self):
        self.pointer.return_value = {"activation_ready": True, "status": "supported"}
        with urlopen(self.server.session_url, timeout=5) as response:
            self.assertIn('"activation_ready": true', response.read().decode())
        self.pointer.return_value = {"activation_ready": False, "status": "unknown"}
        with urlopen(self.server.session_url, timeout=5) as response:
            self.assertIn('"activation_ready": false', response.read().decode())
        self.assertEqual(self.pointer.call_count, 2)
        self.assertEqual(
            (Path(self.directory.name) / "niri/config.kdl").read_text(), "animations {}\n"
        )
        self.assertFalse(self.registry.exists())

    def test_cross_origin_save_and_parameter_injection_do_not_write(self):
        document = {"schema": 3, "name": "Test", "effect": {}}
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.request(document, Origin="https://example.com"), timeout=5)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()
        self.assertFalse(self.registry.exists())
        document["effect"] = {"custom-shader": "not accepted"}
        with patch("niri_fx.studio.read_shell_presets", return_value=shell_registry()):
            with self.assertRaises(HTTPError) as caught:
                urlopen(self.request(document), timeout=5)
        self.assertEqual(caught.exception.code, 400)
        caught.exception.close()
        self.assertFalse(self.registry.exists())

    def test_favorites_are_persisted_and_reject_unknown_values(self):
        request = self.request({"favorites": ["iris-bloom", "balanced"]})
        request.full_url = self.server.origin + "/preferences"
        with urlopen(request, timeout=5) as response:
            self.assertTrue(json.load(response)["ok"])
        preferences = self.registry.parent / "studio-preferences.json"
        self.assertEqual(
            json.loads(preferences.read_text())["favorites"], ["balanced", "iris-bloom"]
        )
        with urlopen(self.server.session_url, timeout=5) as response:
            self.assertIn('"favorites": ["balanced", "iris-bloom"]', response.read().decode())
        original = preferences.read_bytes()
        request = self.request({"favorites": ["../../unowned"]})
        request.full_url = self.server.origin + "/preferences"
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 400)
        caught.exception.close()
        self.assertEqual(preferences.read_bytes(), original)

    def test_slice_schema_three_is_saved_without_replacing_base_resize(self):
        document = {"schema": 3, "name": "Sliced", "effect": {"family": "slices", "slice_count": 9}}
        with patch("niri_fx.studio.read_shell_presets", return_value=shell_registry()):
            with urlopen(self.request(document), timeout=5) as response:
                saved = json.load(response)
        self.assertEqual(saved["id"], "niri-fx-custom-sliced")
        registered = json.loads(self.registry.read_text())["presets"][0]
        self.assertIn("slices_color", registered["types"]["window-close"]["custom-shader"])
        self.assertEqual(
            registered["types"]["window-resize"],
            shell_registry()["presets"][0]["types"]["window-resize"],
        )

    def test_library_review_apply_and_restore_use_the_same_portable_selection(self):
        config = Path(self.directory.name) / "niri/config.kdl"
        original = config.read_bytes()
        selection = {
            "document": effect_document(
                "Night Motion", Profile(PRESETS["zipper"], PRESETS["frost-vanish"])
            ),
            "allow_resize": False,
            "allow_movement": False,
        }

        def post(route, body):
            request = self.request(body)
            request.full_url = self.server.origin + route
            with urlopen(request, timeout=5) as response:
                return json.load(response)

        # This HTTP contract runs without Niri on CI. The native adapter harness
        # separately checks Review and Apply against the real compositor parser.
        with patch("niri_fx.setup.validate_config"):
            review = post("/review", selection)
            self.assertEqual(config.read_bytes(), original)
            applied = post("/apply", {"selection": selection, "expected": review["plan_sha256"]})
        self.assertTrue(applied["changed"])
        self.assertIn("niri-fx managed", config.read_text())
        rendered = (config.parent / "nirifx/animations.kdl").read_text()
        self.assertNotIn("window-resize", rendered)
        post("/restore", {})
        self.assertEqual(config.read_bytes(), original)
        self.assertFalse((config.parent / "nirifx/animations.kdl").exists())

    def test_library_routes_require_the_session_and_reject_client_paths(self):
        listing = self.server.origin + "/library?token=" + self.token
        with urlopen(listing, timeout=5) as response:
            self.assertEqual(json.load(response)["customs"], {})
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.server.origin + "/library", timeout=5)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()
        doc = {"schema": 3, "name": "Saved Online Look", "effect": {"family": "slices"}}
        for route in ("store", "profiles", "review", "apply", "restore"):
            request = self.request(doc, Origin="https://example.com")
            request.full_url = self.server.origin + "/" + route
            with self.assertRaises(HTTPError) as caught:
                urlopen(request, timeout=5)
            self.assertEqual(caught.exception.code, 403)
            caught.exception.close()
        request = self.request({"document": doc, "expected": None})
        request.full_url = self.server.origin + "/store"
        with urlopen(request, timeout=5) as response:
            self.assertEqual(json.load(response)["name"], doc["name"])
        with urlopen(listing, timeout=5) as response:
            self.assertIn("custom-saved-online-look", json.load(response)["customs"])
        self.assertFalse(self.registry.exists())
        with urlopen(listing, timeout=5) as response:
            expected = json.load(response)["managed"]["custom-saved-online-look"]["expected"]
        request = self.request(
            {
                "action": "rename",
                "id": "custom-saved-online-look",
                "expected": expected,
                "name": "Renamed Look",
            }
        )
        request.full_url = self.server.origin + "/profiles"
        with urlopen(request, timeout=5) as response:
            self.assertEqual(json.load(response)["name"], "Renamed Look")
        with urlopen(listing, timeout=5) as response:
            profiles = json.load(response)["managed"]
        self.assertNotIn("custom-saved-online-look", profiles)
        request = self.request(
            {
                "action": "remove",
                "id": "custom-renamed-look",
                "expected": profiles["custom-renamed-look"]["expected"],
            }
        )
        request.full_url = self.server.origin + "/profiles"
        with urlopen(request, timeout=5) as response:
            self.assertTrue(json.load(response)["changed"])
        for route in ("profiles", "review", "apply", "restore"):
            request = self.request({"path": "arbitrary", "command": "arbitrary"})
            request.full_url = self.server.origin + "/" + route
            with self.assertRaises(HTTPError) as caught:
                urlopen(request, timeout=5)
            self.assertEqual(caught.exception.code, 400)
            caught.exception.close()


if __name__ == "__main__":
    unittest.main()
