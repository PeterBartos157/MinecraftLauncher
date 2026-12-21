import tempfile
import unittest
from pathlib import Path

from launcher.delete import delete_version


class DeleteTests(unittest.TestCase):
    def test_removes_only_version(self):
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
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "versions").mkdir()
            (root / "outside").mkdir()
            (root / "versions" / "link").symlink_to(root / "outside", target_is_directory=True)
            for name in ("../outside", "..", "link"):
                with self.assertRaises(ValueError):
                    delete_version(root, name)
            self.assertTrue((root / "outside").exists())


if __name__ == "__main__":
    unittest.main()
