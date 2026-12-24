"""Check background discovery and rendering."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from launcher.backgrounds import background_files, render_background, starting_index, INTERVAL_MS


class BackgroundTests(unittest.TestCase):
    def test_discovery_and_random_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("b.webp", "a.PNG", "notes.txt"):
                (root / name).touch()
            self.assertEqual([p.name for p in background_files(root)], ["a.PNG", "b.webp"])
        with patch("launcher.backgrounds.random.randrange", return_value=2) as choose:
            self.assertEqual(starting_index(3), 2)
            choose.assert_called_once_with(3)
        self.assertEqual(starting_index(0), 0)
        self.assertEqual(INTERVAL_MS, 15000)

    def test_portrait_and_landscape_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            for size in ((40, 100), (100, 40)):
                path = Path(tmp) / "image.png"
                Image.new("RGB", size, "red").save(path)
                result = render_background(path, (120, 66))
                self.assertEqual(result.size, (120, 66))
                self.assertEqual(result.getpixel((60, 33)), (255, 0, 0))
