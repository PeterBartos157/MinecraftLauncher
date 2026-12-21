"""Test safe removal of local versions."""

import tempfile
import unittest
from pathlib import Path

from launcher.delete import delete_version


class DeleteTests(unittest.TestCase):
    """Test version deletion safeguards."""
    def test_removes_only_version(self):
        """
        Verify removes only version.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            version = root / "versions" / "test"
            version.mkdir(parents=True)
            (version / "test.jar").touch()
            saves = root / "saves"
            saves.mkdir()
            delete_version(root, "test")
            self.assertFalse(version.exists())
            self.assertTrue(saves.exists())

    def test_rejects_traversal_and_links(self):
        """
        Verify rejects traversal and links.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "versions").mkdir()
            (root / "outside").mkdir()
            for name in ("../outside", ".."):
                with self.assertRaises(ValueError):
                    delete_version(root, name)
            try:
                (root / "versions" / "link").symlink_to(root / "outside", target_is_directory=True)
            except OSError:
                self.skipTest("Creating symlinks requires additional permissions.")
            with self.assertRaises(ValueError):
                delete_version(root, "link")
            self.assertTrue((root / "outside").exists())


if __name__ == "__main__":
    unittest.main()
