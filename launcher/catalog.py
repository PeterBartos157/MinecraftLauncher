"""Mojang's public Java Edition version catalog."""

import json
import re
import tempfile
from pathlib import Path

from .core import safe_path, write_json
from .install import fetch_json, download, prepare_game

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"


def fetch_catalog(state):
    """
    Fetch and cache Mojang versions.

    Args:
    - Path: Launcher data directory

    Returns:
    - list[dict]
    """
    data = fetch_json(MANIFEST_URL)
    entries = data.get("versions", [])
    if not entries or not all(isinstance(v, dict) and "id" in v and "url" in v for v in entries):
        raise ValueError("Invalid Mojang version catalog")
    write_json(state / "catalog.json", data)
    return entries


def cached_catalog(state):
    """
    Read the cached version catalog.

    Args:
    - Path: Launcher data directory

    Returns:
    - list[dict]
    """
    try:
        data = json.loads((state / "catalog.json").read_text(encoding="utf-8"))
        return data.get("versions", [])
    except (OSError, ValueError, AttributeError):
        return []


def install_version(root, state, entry, report, reinstall=False):
    """
    Install or reinstall a version.

    Args:
    - Path: Minecraft directory
    - Path: Launcher data directory
    - dict: Version metadata entry
    - Callable: Progress callback
    - bool: Force a fresh client download

    Returns:
    - None
    """
    version = entry["id"]
    if not re.fullmatch(r"[A-Za-z0-9._+\-]+", version) or version in (".", ".."):
        raise ValueError("Unsupported version identifier")
    folder = safe_path(root / "versions", version)
    folder.mkdir(parents=True, exist_ok=True)
    marker = folder / ".launcher-installing"
    marker.touch()
    state.mkdir(parents=True, exist_ok=True)
    report(f"Downloading metadata for {version}…")
    with tempfile.TemporaryDirectory(dir=state) as temp:
        path = Path(temp) / "version.json"
        download(entry["url"], path, entry.get("sha1"))
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("id") != version or not data.get("mainClass") or not data.get("downloads",
            {}).get("client"):
            raise ValueError("This historical version has unsupported launch metadata.")
        if data.get("inheritsFrom"):
            raise ValueError("Inherited versions are not supported.")
        (folder / (version + ".json")).write_bytes(path.read_bytes())
    if reinstall:
        client = data["downloads"]["client"]
        report(f"Reinstalling {version} client…")
        download(client["url"], folder / (version + ".jar"), client.get("sha1"))
    prepare_game(root, state, version, data, report)
    marker.unlink(missing_ok=True)
    report(f"{version} installed.")
