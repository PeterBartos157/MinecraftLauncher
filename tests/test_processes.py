"""Test stopping launcher-owned processes."""

import subprocess
import sys
import unittest
from unittest.mock import patch

from launcher.processes import stop_process, hidden_console_options


class ProcessTests(unittest.TestCase):
    """Test stopping launcher-owned processes."""
    def test_console_options(self):
        with patch("launcher.processes.os.name", "nt"), patch(
            "launcher.processes.subprocess.CREATE_NO_WINDOW", 0x08000000, create=True
        ):
            self.assertEqual(hidden_console_options(), {"creationflags": 0x08000000})
        with patch("launcher.processes.os.name", "posix"):
            self.assertEqual(hidden_console_options(), {})

    def test_stops_owned_process(self):
        """
        Verify stops owned process.

        Args:
        - None

        Returns:
        - None
        """
        process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        try:
            stop_process(process)
            self.assertIsNotNone(process.poll())
            stop_process(process)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


if __name__ == "__main__":
    unittest.main()
