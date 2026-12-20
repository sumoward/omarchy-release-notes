import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = REPO_ROOT / "omarchy-release-notes"

loader = importlib.machinery.SourceFileLoader("omarchy_release_notes", str(CLI_PATH))
spec = importlib.util.spec_from_loader("omarchy_release_notes", loader)
cli = importlib.util.module_from_spec(spec)
loader.exec_module(cli)


class ReleaseNotesCliTests(unittest.TestCase):
    def test_parse_version_tuple_ordering(self) -> None:
        v460rc1 = cli.parse_version_tuple("v4.6.0rc1")
        v460 = cli.parse_version_tuple("v4.6.0")
        v461 = cli.parse_version_tuple("4.6.1-1")
        self.assertIsNotNone(v460rc1)
        self.assertLess(v460rc1, v460)
        self.assertLess(v460, v461)

    def test_summarize_release_body_classifies_breaking_highlights_fixes(self) -> None:
        body = """
## Breaking Changes
- Removed legacy `waybar` config override
- Updated `shell.json` schema for bar sections

## Highlights
- Redesigned Display panel with drag-and-drop layout
- New keybinding for quick workspace switching

## Bug Fixes
- Fix crash when all monitors disconnect during lock
- Restore theme wallpaper after reload
"""
        summary = cli.summarize_release_body(body)
        self.assertGreaterEqual(len(summary["breaking"]), 2)
        self.assertTrue(any("shell.json" in item for item in summary["breaking"]))
        self.assertTrue(any("keybinding" in item.lower() for item in summary["breaking"]))
        self.assertTrue(any("Display panel" in item for item in summary["highlights"]))
        self.assertTrue(any("crash" in item.lower() for item in summary["fixes"]))

    def test_build_status_identifies_pending_and_breaking(self) -> None:
        releases = [
            {
                "tag": "v4.6.2",
                "name": "Omarchy 4.6.2",
                "published_at": "2026-12-14T00:00:00Z",
                "prerelease": False,
                "url": "https://github.com/omacom/omarchy/releases/tag/v4.6.2",
                "summary": {
                    "breaking": ["Updated shell.json idle keys"],
                    "highlights": ["Faster panel rendering"],
                    "fixes": ["Fix lock screen flicker"],
                },
            },
            {
                "tag": "v4.6.1",
                "name": "Omarchy 4.6.1",
                "published_at": "2026-12-10T00:00:00Z",
                "prerelease": False,
                "url": "https://github.com/omacom/omarchy/releases/tag/v4.6.1",
                "summary": {"breaking": [], "highlights": ["Monitor panel"], "fixes": []},
            },
        ]
        status = cli.build_status("4.6.1-1", releases, "cache", None)
        self.assertFalse(status["up_to_date"])
        self.assertEqual(status["pending_count"], 1)
        self.assertEqual(status["breaking_count"], 1)
        self.assertEqual(status["bar_text"], "v4.6.2 (!)")

        up_to_date = cli.build_status("4.6.2-1", releases, "cache", None)
        self.assertTrue(up_to_date["up_to_date"])
        self.assertEqual(up_to_date["pending_count"], 0)

    def test_open_url_rejects_unsafe_tag(self) -> None:
        self.assertEqual(cli.open_url("../../evil"), 2)

    def test_atomic_cache_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
                cli.atomic_write_json(cli.cache_path(), {"fetched_at": 123, "releases": []})
                loaded = cli.load_cache()
                self.assertIsNotNone(loaded)
                self.assertEqual(loaded["fetched_at"], 123)
                mode = os.stat(cli.cache_path()).st_mode & 0o777
                self.assertEqual(mode, 0o600)

    def test_fetch_releases_rejects_oversized_response(self) -> None:
        class OversizedResponse:
            headers = {"Content-Length": "999999"}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                return b"x" * (n if n > 0 else 1024)

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
                with mock.patch.object(cli.urllib.request, "urlopen", return_value=OversizedResponse()):
                    releases, source, error = cli.fetch_releases(force_refresh=True, max_bytes=128)
                    self.assertEqual(releases, [])
                    self.assertEqual(source, "error")
                    self.assertIn("exceeds 128 bytes", error or "")

    def test_fetch_releases_rejects_oversized_chunked_stream(self) -> None:
        class ChunkedOversizedResponse:
            headers = {}

            def __init__(self) -> None:
                self.reads = 0

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                self.reads += 1
                if self.reads > 20:
                    return b""
                return b"a" * min(64, n if n > 0 else 64)

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
                with mock.patch.object(cli.urllib.request, "urlopen", return_value=ChunkedOversizedResponse()):
                    releases, source, error = cli.fetch_releases(force_refresh=True, max_bytes=100)
                    self.assertEqual(releases, [])
                    self.assertEqual(source, "error")
                    self.assertIn("exceeds 100 bytes", error or "")

    def test_fetch_releases_enforces_total_timeout(self) -> None:
        import time as _time

        class SlowDripResponse:
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                _time.sleep(0.06)
                return b" "

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
                with mock.patch.object(cli.urllib.request, "urlopen", return_value=SlowDripResponse()):
                    releases, source, error = cli.fetch_releases(force_refresh=True, total_timeout=0.1)
                    self.assertEqual(releases, [])
                    self.assertEqual(source, "error")
                    self.assertIn("total timeout", error or "")

    def test_fetch_releases_enforces_wall_clock_deadline_during_urlopen(self) -> None:
        import time as _time

        def stalled_urlopen(*args, **kwargs):
            _time.sleep(0.5)
            raise AssertionError("should have timed out before urlopen returned")

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
                with mock.patch.object(cli.urllib.request, "urlopen", side_effect=stalled_urlopen):
                    started = _time.monotonic()
                    releases, source, error = cli.fetch_releases(force_refresh=True, total_timeout=0.1)
                    elapsed = _time.monotonic() - started
                    self.assertLess(elapsed, 0.35)
                    self.assertEqual(releases, [])
                    self.assertEqual(source, "error")
                    self.assertIn("total timeout", error or "")

    def test_status_cli_falls_back_to_stale_cache_on_whole_request_deadline(self) -> None:
        import io
        import time as _time

        def stalled_urlopen(*args, **kwargs):
            _time.sleep(0.5)
            raise AssertionError("should have timed out")

        cached_payload = {
            "fetched_at": 1,
            "etag": '"old"',
            "releases": [
                {
                    "tag": "v4.6.1",
                    "name": "Omarchy 4.6.1",
                    "published_at": "2026-12-10T00:00:00Z",
                    "prerelease": False,
                    "url": "https://github.com/omacom/omarchy/releases/tag/v4.6.1",
                    "summary": {"breaking": [], "highlights": ["Cached item"], "fixes": []},
                }
            ],
        }

        with tempfile.TemporaryDirectory() as tmp:
            env = {"XDG_CACHE_HOME": tmp, "OMARCHY_RELEASE_NOTES_INSTALLED_VERSION": "4.6.1"}
            with mock.patch.dict(os.environ, env):
                cli.atomic_write_json(cli.cache_path(), cached_payload)
                buf = io.StringIO()
                with (
                    mock.patch.object(cli, "TOTAL_FETCH_TIMEOUT_SECONDS", 0.1),
                    mock.patch.object(cli.urllib.request, "urlopen", side_effect=stalled_urlopen),
                    mock.patch("sys.stdout", buf),
                ):
                    started = _time.monotonic()
                    rc = cli.main(["status", "--json", "--refresh"])
                    elapsed = _time.monotonic() - started
                self.assertEqual(rc, 0)
                self.assertLess(elapsed, 0.35)
                out = json.loads(buf.getvalue())
                self.assertEqual(out["source"], "stale-cache")
                self.assertEqual(out["latest_version"], "v4.6.1")
                self.assertIn("total timeout", out["error"] or "")

    def test_slow_chunked_framing_returns_at_deadline_without_blocking_on_close(self) -> None:
        import socket as _socket
        import threading as _threading
        import time as _time

        stop_server = _threading.Event()
        srv = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
        srv.setsockopt(_socket.SOL_SOCKET, _socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]
        srv.listen(1)

        def _serve() -> None:
            try:
                srv.settimeout(2.0)
                conn, _ = srv.accept()
            except OSError:
                return
            with conn:
                try:
                    conn.settimeout(1.0)
                    conn.recv(4096)
                    conn.sendall(
                        b"HTTP/1.1 200 OK\r\n"
                        b"Content-Type: application/json\r\n"
                        b"Transfer-Encoding: chunked\r\n\r\n"
                    )
                    # Drip bytes of a chunk-size framing line slowly so read1() blocks on readline().
                    for _ in range(20):
                        if stop_server.is_set():
                            break
                        conn.sendall(b"0")
                        _time.sleep(0.05)
                except OSError:
                    pass

        thread = _threading.Thread(target=_serve, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
                    with mock.patch.object(cli, "RELEASES_API_URL", f"http://127.0.0.1:{port}/releases"):
                        started = _time.monotonic()
                        releases, source, error = cli.fetch_releases(force_refresh=True, total_timeout=0.15)
                        elapsed = _time.monotonic() - started
                        self.assertLess(elapsed, 0.35)
                        self.assertEqual(releases, [])
                        self.assertEqual(source, "error")
                        self.assertIn("total timeout", error or "")
        finally:
            stop_server.set()
            srv.close()
            thread.join(timeout=1.0)


if __name__ == "__main__":
    unittest.main()
