"""Test version catalog caching and installation."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from launcher.catalog import cached_catalog, fetch_catalog, install_version
from launcher.core import versions


class CatalogTests(unittest.TestCase):
    """Test catalog caching and installation."""
    def test_fetch_and_cache(self):
        """
        Verify fetch and cache.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            data = {"versions": [{"id": "test", "url": "https://example.test/version",
                "type": "release"}]}
            with patch("launcher.catalog.fetch_json", return_value=data):
                self.assertEqual(fetch_catalog(state), data["versions"])
            self.assertEqual(cached_catalog(state), data["versions"])

    def test_install_marker_and_success(self):
        """
        Verify install marker and success.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            root, state = Path(tmp) / "game", Path(tmp) / "state"
            entry = {"id": "test", "url": "https://example.test/version"}
            def fake_download(url, path, digest):
                """
                Simulate a metadata download.

                Args:
                - str: HTTPS URL
                - Path: File path
                - str | None: Expected file checksum

                Returns:
                - None
                """
                path.write_text(json.dumps({"id": "test", "mainClass": "Main",
                    "downloads": {"client": {"url": url}}}))
            def fake_prepare(root, state, version, data, report):
                """
                Simulate game preparation.

                Args:
                - Path: Minecraft directory
                - Path: Launcher data directory
                - str: Minecraft version ID
                - dict: Metadata or JSON data
                - Callable: Progress callback

                Returns:
                - None
                """
                folder = root / "versions" / version
                (folder / "test.jar").touch()
                self.assertEqual(versions(root), [])
            with patch("launcher.catalog.download",
                side_effect=fake_download), patch("launcher.catalog.prepare_game",
                    side_effect=fake_prepare):
                install_version(root, state, entry, lambda _: None)
            self.assertEqual(versions(root), ["test"])

    def test_reject_unsafe_version(self):
        """
        Verify reject unsafe version.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                install_version(Path(tmp), Path(tmp), {"id": "../escape"}, lambda _: None)


if __name__ == "__main__":
    unittest.main()
