"""Test icon painting without a display."""
import unittest
from unittest.mock import patch

from launcher.icons import icon


class IconTests(unittest.TestCase):
    def test_normal_and_dim_icons_leave_transparent_pixels_unpainted(self):
        for brightness, expected in ((1.0, "#253445"), (0.55, "#141d26")):
            with self.subTest(brightness=brightness):
                with patch("launcher.icons.tk.PhotoImage") as image:
                    icon(None, "play", brightness=brightness)
                    puts = image.return_value.put.call_args_list
                    self.assertTrue(puts)
                    self.assertTrue(all(call.args[0] == expected for call in puts))
                    self.assertNotIn((0, 0), [call.args[1] for call in puts])


if __name__ == "__main__":
    unittest.main()
