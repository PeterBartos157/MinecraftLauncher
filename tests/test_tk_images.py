"""Check the portable Pillow-to-Tk image bridge."""
import unittest
from unittest.mock import patch

from PIL import Image
from launcher.tk_images import photo_image


class TkImageTests(unittest.TestCase):
    def test_binary_ppm(self):
        image = Image.new("RGBA", (2, 1), (12, 34, 56, 255))
        master = object()
        with patch("launcher.tk_images.tk.PhotoImage") as create:
            result = photo_image(image, master)
        self.assertIs(result, create.return_value)
        create.assert_called_once_with(
            master=master, format="PPM",
            data=b"P6\n2 1\n255\n" + bytes((12, 34, 56)) * 2
        )
