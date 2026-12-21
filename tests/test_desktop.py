"""Test Linux desktop integration."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from launcher.desktop import APP_CLASS, APP_ID, desktop_quote, install_desktop


class DesktopTests(unittest.TestCase):
    """Check desktop entry generation."""

    def test_installs_entry(self):
        """
        Verify the entry and icon are installed.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"XDG_DATA_HOME": tmp}), patch("sys.platform", "linux"):
                entry = install_desktop()
            content = entry.read_text()
            self.assertEqual(entry.name, "MinecraftLauncher.desktop")
            self.assertIn(f"StartupWMClass={APP_CLASS}", content)
            self.assertIn("Name=Minecraft Launcher", content)
            icon = Path(tmp) / "icons/hicolor/256x256/apps/minecraft-offline-launcher.png"
            self.assertTrue(icon.is_file())

    def test_class_matches_tk_title_case(self):
        """
        Verify the desktop class matches Tk title casing.

        Args:
        - None

        Returns:
        - None
        """
        import tkinter as tk

        interp = tk.Tcl()
        self.assertEqual(APP_CLASS, interp.call("string", "totitle", APP_ID))

    def test_quotes_command(self):
        """
        Verify desktop command quoting.

        Args:
        - None

        Returns:
        - None
        """
        self.assertEqual(desktop_quote("/a b/launcher"), '"/a b/launcher"')


if __name__ == "__main__":
    unittest.main()
