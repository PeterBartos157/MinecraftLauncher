"""Downloads missing game files and installs a private Temurin runtime."""
import hashlib
import json
import os
import platform
import tarfile
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from .core import library_artifacts, safe_path, os_name


def request(url):
    """
    Open an HTTPS response.

    Args:
    - str: HTTPS URL

    Returns:
    - HTTPResponse
    """
    if not url.startswith("https://"):
        raise ValueError("Downloads require HTTPS")
    return urllib.request.urlopen(urllib.request.Request(url,
        headers={"User-Agent": "PythonOfflineLauncher/1.0"}), timeout=60)


def fetch_json(url):
    """
    Download and parse JSON.

    Args:
    - str: HTTPS URL

    Returns:
    - dict | list
    """
    with request(url) as response:
        return json.load(response)


def download(url, target, digest=None, algorithm="sha1"):
    """
    Download and verify a file.

    Args:
    - str: HTTPS URL
    - Path: Destination path
    - str | None: Expected file checksum
    - str: Hash algorithm

    Returns:
    - None
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=target.parent)
    try:
        h = hashlib.new(algorithm)
        with os.fdopen(fd, "wb") as out, request(url) as response:
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
                h.update(chunk)
        if digest and h.hexdigest().lower() != digest.lower():
            raise ValueError(f"Checksum mismatch: {target.name}")
        os.replace(temp, target)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def ensure_file(info, target):
    """
    Download a missing or incomplete file.

    Args:
    - dict: Download metadata
    - Path: Destination path

    Returns:
    - None
    """
    if target.is_file() and (not info.get("size") or target.stat().st_size == info["size"]):
        return
    if not info.get("url"):
        raise ValueError(f"No download URL for {target.name}")
    download(info["url"], target, info.get("sha1"))


def prepare_game(root, state, version, data, report):
    """
    Prepare game files and assets.

    Args:
    - Path: Minecraft directory
    - Path: Launcher data directory
    - str: Minecraft version ID
    - dict: Metadata or JSON data
    - Callable: Progress callback

    Returns:
    - None
    """
    report("Checking game files…")
    client = data.get("downloads", {}).get("client")
    if client:
        ensure_file(client, root / "versions" / version / (version + ".jar"))
    native_dir = state / "natives" / version
    native_dir.mkdir(parents=True, exist_ok=True)
    for artifact, native in library_artifacts(data):
        path = safe_path(root / "libraries", artifact["path"])
        ensure_file(artifact, path)
        if native or "natives-" in path.name:
            # Only extract native binaries, never arbitrary archive paths.
            with zipfile.ZipFile(path) as archive:
                for entry in archive.infolist():
                    name = Path(entry.filename).name
                    if name.lower().endswith((".so", ".dll", ".dylib", ".jnilib")):
                        for folder in (native_dir, native_dir / "java"):
                            folder.mkdir(parents=True, exist_ok=True)
                            (folder / name).write_bytes(archive.read(entry))
    index = data.get("assetIndex")
    if index:
        index_path = safe_path(root / "assets/indexes", index["id"] + ".json")
        ensure_file(index, index_path)
        objects = json.loads(index_path.read_text(encoding="utf-8")).get("objects", {})
        for i, obj in enumerate(objects.values(), 1):
            digest = obj["hash"]
            if len(digest) != 40 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("Invalid asset hash")
            path = root / "assets/objects" / digest[:2] / digest
            if not path.is_file() or path.stat().st_size != obj["size"]:
                report(f"Downloading assets {i}/{len(objects)}…")
                download(f"https://resources.download.minecraft.net/{digest[:2]}/{digest}",
                    path, digest)
    logging = data.get("logging", {}).get("client", {}).get("file")
    if logging:
        ensure_file(logging, safe_path(root / "assets/log_configs", logging["id"]))


def install_java(state, major, report):
    """
    Install a private Java runtime.

    Args:
    - Path: Launcher data directory
    - int: Java major version
    - Callable: Progress callback

    Returns:
    - None
    """
    machine = platform.machine().lower()
    arch = {"x86_64": "x64", "amd64": "x64", "aarch64": "aarch64", "arm64": "aarch64"}.get(machine)
    if not arch:
        raise RuntimeError(f"Unsupported Java architecture: {machine}")
    query = urllib.parse.urlencode({"architecture": arch, "image_type": "jre", "os": os_name(),
        "vendor": "eclipse"})
    releases = fetch_json(f"https://api.adoptium.net/v3/assets/latest/{major}/hotspot?{query}")
    if not releases:
        raise RuntimeError(f"No Temurin Java {major} runtime available for this platform")
    package = releases[0]["binary"]["package"]
    base = state / "java"
    base.mkdir(parents=True, exist_ok=True)
    destination = base / f"temurin-{major}"
    if destination.exists():
        raise RuntimeError(f"Incomplete runtime at {destination}; remove it and retry")
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        tmp = Path(tmp)
        archive = tmp / "runtime"
        report(f"Downloading Java {major}…")
        download(package["link"], archive, package["checksum"], "sha256")
        extracted = tmp / "extracted"
        extracted.mkdir()
        report("Installing private Java runtime…")
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as z:
                for entry in z.infolist():
                    safe_path(extracted, entry.filename)
                z.extractall(extracted)
        else:
            with tarfile.open(archive) as t:
                t.extractall(extracted, filter="data")
        extracted.rename(destination)
