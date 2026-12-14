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


if __name__ == "__main__":
    unittest.main()
