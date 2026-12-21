"""Test launcher metadata and launch arguments."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from launcher.core import (allowed, expand_args, launch_command, metadata, offline_uuid,
                           remember_name, required_java, valid_name, versions, safe_path)


class LauncherTests(unittest.TestCase):
    """Test launcher metadata and argument handling."""
    def test_names_and_uuid(self):
        """
        Verify names and uuid.

        Args:
        - None

        Returns:
        - None
        """
        self.assertTrue(valid_name("Player_123"))
        self.assertFalse(valid_name("bad name"))
        self.assertFalse(valid_name("ab"))
        self.assertTrue(valid_name("a" * 30))
        self.assertFalse(valid_name("a" * 31))
        self.assertEqual(offline_uuid("Notch"), "b50ad385-829d-3141-a216-7e7d7539ba7f")
        self.assertEqual(remember_name(["a", "b", "c", "d", "e"], "f"), ["f", "a", "b", "c", "d"])
        self.assertEqual(remember_name(["a", "b"], "b"), ["b", "a"])

    def test_rules(self):
        """
        Verify rules.

        Args:
        - None

        Returns:
        - None
        """
        with patch("launcher.core.os_name", return_value="linux"):
            self.assertTrue(allowed({"rules": [{"action": "allow", "os": {"name": "linux"}}]}))
            self.assertFalse(allowed({"rules": [{"action": "allow",
                "features": {"is_demo_user": True}}]}))
            self.assertFalse(allowed({"rules": [{"action": "allow"}, {"action": "disallow",
                "os": {"name": "linux"}}]}))
        self.assertEqual(expand_args(["--name", "${name}"], {"name": "Player"}), ["--name",
            "Player"])
        with self.assertRaises(ValueError):
            expand_args(["${missing}"], {})

    def test_local_version_command(self):
        """
        Verify local version command.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "game"
            state = Path(tmp) / "state"
            folder = root / "versions" / "test"
            folder.mkdir(parents=True)
            data = {"id": "test", "mainClass": "example.Main", "javaVersion": {"majorVersion": 25},
                    "arguments": {"jvm": ["-cp", "${classpath}"],
                                  "game": ["--username", "${auth_player_name}", "--uuid",
                                      "${auth_uuid}"]}}
            (folder / "test.json").write_text(json.dumps(data))
            (folder / "test.jar").touch()
            self.assertEqual(versions(root), ["test"])
            self.assertEqual(required_java(metadata(root, "test")), 25)
            command = launch_command(root, state, "test", "Notch", "java")
            self.assertIn("example.Main", command)
            self.assertIn("Notch", command)
            self.assertIn(offline_uuid("Notch"), command)
            with self.assertRaises(ValueError):
                safe_path(root, "../escape")
            with self.assertRaises(ValueError):
                metadata(root, "../test")

    def test_inherited_versions_rejected(self):
        """
        Verify inherited versions rejected.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "versions" / "mod"
            folder.mkdir(parents=True)
            (folder / "mod.json").write_text('{"inheritsFrom": "vanilla"}')
            with self.assertRaises(ValueError):
                metadata(Path(tmp), "mod")


if __name__ == "__main__":
    unittest.main()
