"""Test packaged update staging and validation."""

import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from launcher import updater


class UpdaterTests(unittest.TestCase):
    def test_check_does_not_download_executable(self):
        commit = "a" * 40
        name = "MinecraftLauncher-linux"
        release = {"tag_name": "build-" + commit,
                   "assets": [{"name": name}, {"name": "update-manifest.json"}]}
        manifest = {"commit": commit, "files": {name: "c" * 64}}
        responses = [json.dumps(release).encode(), json.dumps(manifest).encode()]
        with patch.object(updater.sys, "frozen", True, create=True), \
             patch.object(updater, "BUILD_COMMIT", "b" * 40), \
             patch.object(updater, "asset_name", return_value=name), \
             patch.object(updater, "get_url", side_effect=[io.BytesIO(r) for r in responses]) as get:
            self.assertEqual(updater.check_update(), ("build-" + commit, name, "c" * 64))
            self.assertEqual(get.call_count, 2)

    """Test release staging and checksum validation."""
    def test_removes_previous_after_start(self):
        """
        Verify the packaged launcher removes its backup.

        Args:
        - None

        Returns:
        - None
        """
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "launcher"
            backup = Path(tmp) / "launcher.previous"
            target.write_bytes(b"current")
            backup.write_bytes(b"previous")
            with patch.object(updater.sys, "frozen", True, create=True), \
                 patch.object(updater.sys, "executable", str(target)):
                updater.cleanup_previous()
            self.assertFalse(backup.exists())
            self.assertEqual(target.read_bytes(), b"current")

    def test_source_build_skips_network(self):
        """
        Verify source build skips network.

        Args:
        - None

        Returns:
        - None
        """
        with patch.object(updater, "get_url") as get:
            self.assertIsNone(updater.stage_update())
            get.assert_not_called()

    def test_stages_verified_release(self):
        """
        Verify stages verified release.

        Args:
        - None

        Returns:
        - None
        """
        commit = "a" * 40
        payload = b"standalone executable"
        digest = hashlib.sha256(payload).hexdigest()
        name = "MinecraftLauncher-linux"
        release = {"tag_name": "build-" + commit,
                   "assets": [{"name": name}, {"name": "update-manifest.json"}]}
        manifest = {"commit": commit, "files": {name: digest}}
        responses = [json.dumps(release).encode(), json.dumps(manifest).encode(), payload]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "launcher"
            target.write_bytes(b"old")
            with patch.object(updater.sys, "frozen", True, create=True), \
                 patch.object(updater.sys, "executable", str(target)), \
                 patch.object(updater, "BUILD_COMMIT", "b" * 40), \
                 patch.object(updater, "asset_name", return_value=name), \
                 patch.object(updater, "get_url", side_effect=[io.BytesIO(r) for r in responses]):
                staged, actual_digest = updater.stage_update()
            self.assertEqual(staged.read_bytes(), payload)
            self.assertEqual(actual_digest, digest)
            self.assertEqual(target.read_bytes(), b"old")

    def test_rejects_bad_checksum(self):
        """
        Verify rejects bad checksum.

        Args:
        - None

        Returns:
        - None
        """
        commit = "a" * 40
        name = "MinecraftLauncher-linux"
        responses = [
            json.dumps({"tag_name": "build-" + commit, "assets": [
                {"name": name}, {"name": "update-manifest.json"}]}).encode(),
            json.dumps({"commit": commit, "files": {name: "0" * 64}}).encode(),
            b"wrong",
        ]
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(updater.sys, "frozen", True, create=True), \
             patch.object(updater.sys, "executable", str(Path(tmp) / "launcher")), \
             patch.object(updater, "BUILD_COMMIT", "b" * 40), \
             patch.object(updater, "asset_name", return_value=name), \
             patch.object(updater, "get_url", side_effect=[io.BytesIO(r) for r in responses]):
            with self.assertRaisesRegex(ValueError, "checksum"):
                updater.stage_update()
            self.assertEqual(list(Path(tmp).iterdir()), [])


class WindowsUpdateFlowTests(unittest.TestCase):
    def test_windows_asset_selection(self):
        with patch.object(updater.sys, "platform", "win32"), \
             patch.object(updater.platform, "machine", return_value="AMD64"):
            self.assertEqual(updater.asset_name(), "MinecraftLauncher-windows.exe")

    def test_retries_windows_sharing_violation(self):
        locked = OSError("sharing violation")
        locked.winerror = 32
        with patch.object(updater.os, "replace", side_effect=[locked, None]) as replace, \
             patch.object(updater.time, "sleep") as sleep:
            updater.replace_when_unlocked("staged", "target")
        self.assertEqual(replace.call_count, 2)
        sleep.assert_called_once_with(0.5)

    def test_restart_failure_restores_old_executable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target, staged = root / "launcher.exe", root / "launcher.new"
            target.write_bytes(b"old")
            staged.write_bytes(b"new")
            digest = updater.sha256(staged)
            with patch.object(updater, "state_directory", return_value=root / "state"), \
                 patch.object(updater.subprocess, "Popen", side_effect=[OSError("restart failed"), None]):
                updater.apply_update(target, staged, digest)
            self.assertEqual(target.read_bytes(), b"old")
            self.assertIn("restart failed", (root / "state/updates/update.log").read_text())

    def test_successful_replacement_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target, staged = root / "launcher.exe", root / "launcher.new"
            target.write_bytes(b"old")
            staged.write_bytes(b"new")
            digest = updater.sha256(staged)
            with patch.object(updater, "state_directory", return_value=root / "state"), \
                 patch.object(updater.subprocess, "Popen") as start:
                updater.apply_update(target, staged, digest)
            self.assertEqual(target.read_bytes(), b"new")
            self.assertEqual((root / "launcher.exe.previous").read_bytes(), b"old")
            start.assert_called_once_with([str(target)], env=updater.independent_env())


if __name__ == "__main__":
    unittest.main()
