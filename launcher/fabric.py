"""Fabric version discovery and profile installation."""

import re
import shutil
import shlex
import urllib.parse

from .core import metadata, safe_path, write_json
from .install import fetch_json, prepare_game

META = "https://meta.fabricmc.net/v2/versions"


def fabric_id(game):
    """Return the local version ID for a Fabric game version."""
    if not isinstance(game, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+\-]*", game):
        raise ValueError("Invalid Minecraft version")
    return "fabric-" + game


def fabric_entries(games, official):
    """Build Fabric entries in the order supplied by Fabric."""
    entries = []
    for game in games:
        version = game.get("version")
        if not isinstance(version, str) or version not in official:
            continue
        try:
            local_id = fabric_id(version)
        except ValueError:
            # Some historical Mojang IDs contain spaces unsupported by our installer.
            continue
        entries.append({"id": local_id, "type": "modded", "game": version,
                        "loader": "fabric"})
    return entries


def fabric_profile(game):
    """Fetch the latest stable loader profile for a Minecraft version."""
    fabric_id(game)
    encoded = urllib.parse.quote(game, safe="")
    loaders = fetch_json(f"{META}/loader/{encoded}")
    loader = next((item["loader"]["version"] for item in loaders
                   if item.get("loader", {}).get("stable")), None)
    if not loader:
        raise ValueError("No stable Fabric Loader is available for this version.")
    return fetch_json(f"{META}/loader/{encoded}/{urllib.parse.quote(loader, safe='')}/profile/json")


def maven_library(library):
    """Convert Fabric's Maven coordinates into launcher download metadata."""
    name = library["name"]
    parts = name.split(":")
    if len(parts) != 3 or not all(re.fullmatch(r"[A-Za-z0-9_.+\-]+", p) for p in parts):
        raise ValueError("Unsupported Fabric library coordinate")
    group, artifact, version = parts
    path = f"{group.replace('.', '/')}/{artifact}/{version}/{artifact}-{version}.jar"
    base = library.get("url", "https://maven.fabricmc.net/").rstrip("/")
    result = dict(library)
    result["downloads"] = {"artifact": {"path": path, "url": base + "/" + path}}
    if library.get("sha1"):
        result["downloads"]["artifact"]["sha1"] = library["sha1"]
    if library.get("size"):
        result["downloads"]["artifact"]["size"] = library["size"]
    return result


def merge_profile(base, profile, version):
    """Combine the vanilla metadata with a Fabric loader profile."""
    if not profile.get("mainClass") or profile.get("inheritsFrom") != base.get("id"):
        raise ValueError("Unexpected Fabric profile")
    result = dict(base)
    result.update(id=version, type="modded", mainClass=profile["mainClass"],
                  _launcherFabric=True)
    # Loader libraries take precedence over matching vanilla Maven modules.
    loader_libs = [maven_library(lib) for lib in profile.get("libraries", [])]
    def module(lib):
        return ":".join(lib.get("name", "").split(":")[:2])
    overridden = {module(lib) for lib in loader_libs}
    result["libraries"] = loader_libs + [lib for lib in base.get("libraries", [])
                                          if module(lib) not in overridden]
    if "arguments" in base or "arguments" in profile:
        base_args = base.get("arguments", {})
        if "arguments" not in base:
            base_args = {"game": shlex.split(base.get("minecraftArguments", ""))}
        result["arguments"] = {
            key: profile.get("arguments", {}).get(key, []) + base_args.get(key, [])
            for key in ("jvm", "game")
        }
    return result


def install_fabric(root, state, entry, report, reinstall=False):
    """Install vanilla dependencies and a separate Fabric version."""

    from .catalog import install_version

    game = entry["game"]
    version = fabric_id(game)
    if entry["id"] != version:
        raise ValueError("Invalid Fabric version identifier")
    report(f"Fetching Fabric profile for {game}…")
    profile = fabric_profile(game)
    base_entry = entry["base"]
    if base_entry["id"] != game:
        raise ValueError("Invalid base version")
    base_folder = safe_path(root / "versions", game)
    if not (base_folder / (game + ".json")).is_file() \
    or not (base_folder / (game + ".jar")).is_file():
        install_version(root, state, base_entry, report)
    base = metadata(root, game)
    data = merge_profile(base, profile, version)
    folder = safe_path(root / "versions", version)
    folder.mkdir(parents=True, exist_ok=True)
    marker = folder / ".launcher-installing"
    marker.touch()
    shutil.copyfile(base_folder / (game + ".jar"), folder / (version + ".jar"))
    prepare_game(root, state, version, data, report)
    write_json(folder / (version + ".json"), data)
    marker.unlink(missing_ok=True)
    report(f"{version} installed.")


def instance_directory(root, version, data):
    """Use a separate game directory for each Fabric version."""
    if data.get("_launcherFabric"):
        return safe_path(root / "launcher-instances", version)
    return root


def fetch_fabric_catalog(state, official):
    """Refresh Fabric entries, keeping a separate cache."""
    games = fetch_json(f"{META}/game")
    bases = {entry["id"]: entry for entry in official}
    entries = fabric_entries(games, bases)
    write_json(state / "fabric-catalog.json", {"games": games})
    return entries


def cached_fabric_catalog(state, official):
    """Read cached Fabric versions that have matching Mojang metadata."""
    # pylint: disable=C0415
    from .core import read_json
    try:
        games = read_json(state / "fabric-catalog.json")["games"]
        return fabric_entries(games, {entry["id"] for entry in official})
    except (OSError, ValueError, KeyError, TypeError):
        return []
