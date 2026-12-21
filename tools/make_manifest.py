"""Generate checksums for release executables."""

import hashlib
import json
import os
from pathlib import Path

folder = Path("release")
names = ("MinecraftLauncher-windows.exe", "MinecraftLauncher-linux")
files = {}
for name in names:
    digest = hashlib.sha256()
    with (folder / name).open("rb") as file:
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)
    files[name] = digest.hexdigest()
(folder / "update-manifest.json").write_text(
    json.dumps({"commit": os.environ["GITHUB_SHA"], "files": files}, indent=2), encoding="utf-8")
