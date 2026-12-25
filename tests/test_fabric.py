"""Test Fabric catalog, installation and launch metadata without network access."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from launcher.core import launch_command, metadata, versions
from launcher.fabric import (fabric_entries, fabric_id, install_fabric, instance_directory,
                             merge_profile, maven_library)


class FabricTests(unittest.TestCase):
    def test_catalog_matches_mojang_versions(self):
        games = [{"version": "1.21.1"}, {"version": "unknown"}]
        self.assertEqual(fabric_entries(games, {"1.21.1"}), [
            {"id": "fabric-1.21.1", "type": "modded", "game": "1.21.1", "loader": "fabric"}])
        with self.assertRaises(ValueError):
            fabric_id("../escape")

    def test_catalog_skips_unsupported_historical_ids(self):
        games = [{"version": "1.21.1"}, {"version": "1.14.2 Pre-Release 4"},
                 {"version": "1.20.1"}]
        official = {game["version"] for game in games}
        self.assertEqual([entry["id"] for entry in fabric_entries(games, official)],
                         ["fabric-1.21.1", "fabric-1.20.1"])

    def test_merge_and_launch_separate_instance(self):
        base = {"id": "1.21.1", "type": "release", "mainClass": "Vanilla",
                "downloads": {"client": {"url": "https://example.test/client"}},
                "arguments": {"jvm": ["-cp", "${classpath}"],
                              "game": ["--gameDir", "${game_directory}"]},
                "libraries": []}
        profile = {"inheritsFrom": "1.21.1", "mainClass": "FabricMain",
                   "libraries": [{"name": "net.fabricmc:fabric-loader:0.16.0",
                                  "url": "https://maven.fabricmc.net/"}]}
        merged = merge_profile(base, profile, "fabric-1.21.1")
        self.assertEqual(merged["mainClass"], "FabricMain")
        self.assertEqual(maven_library(profile["libraries"][0])["downloads"]["artifact"]["path"],
                         "net/fabricmc/fabric-loader/0.16.0/fabric-loader-0.16.0.jar")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "versions" / "fabric-1.21.1"
            folder.mkdir(parents=True)
            (folder / "fabric-1.21.1.json").write_text(json.dumps(merged))
            (folder / "fabric-1.21.1.jar").touch()
            artifact = merged["libraries"][0]["downloads"]["artifact"]
            library = root / "libraries" / artifact["path"]
            library.parent.mkdir(parents=True)
            library.touch()
            cmd = launch_command(root, root / "state", "fabric-1.21.1", "Player", "java")
            instance = instance_directory(root, "fabric-1.21.1", merged)
            self.assertIn(str(instance), cmd)
            self.assertTrue((instance / "mods").is_dir())
            self.assertTrue((instance / "shaderpacks").is_dir())
            self.assertIn("FabricMain", cmd)
            self.assertEqual(metadata(root, "fabric-1.21.1")["type"], "modded")

    def test_install_uses_base_jar(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, state = Path(tmp) / "game", Path(tmp) / "state"
            base_folder = root / "versions" / "1.21.1"
            base_folder.mkdir(parents=True)
            (base_folder / "1.21.1.json").write_text(json.dumps(
                {"id": "1.21.1", "mainClass": "Vanilla", "libraries": []}))
            (base_folder / "1.21.1.jar").write_bytes(b"client")
            entry = {"id": "fabric-1.21.1", "game": "1.21.1", "base": {"id": "1.21.1"}}
            profile = {"inheritsFrom": "1.21.1", "mainClass": "FabricMain", "libraries": []}
            with patch("launcher.fabric.fabric_profile", return_value=profile), \
                 patch("launcher.fabric.prepare_game"):
                install_fabric(root, state, entry, lambda _: None)
            self.assertIn("fabric-1.21.1", versions(root))
            self.assertEqual((root / "versions/fabric-1.21.1/fabric-1.21.1.jar").read_bytes(),
                             b"client")


if __name__ == "__main__":
    unittest.main()
