"""Test stopping launcher-owned processes."""

import subprocess
import sys
import unittest

from launcher.processes import stop_process


class ProcessTests(unittest.TestCase):
    """Test stopping launcher-owned processes."""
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
