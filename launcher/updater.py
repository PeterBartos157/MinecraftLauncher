"""GitHub release updates for standalone PyInstaller builds."""
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from .build_info import BUILD_COMMIT
from .core import state_directory

REPOSITORY = "PeterBartos157/MinecraftLauncher"
API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"


def asset_name():
    """
    Identify the platform release asset.

    Args:
    - None

    Returns:
    - str | None
    """
    if platform.machine().lower() not in ("amd64", "x86_64"):
        return None
    if sys.platform == "win32":
        return "MinecraftLauncher-windows.exe"
    if sys.platform.startswith("linux"):
        return "MinecraftLauncher-linux"
    return None


def get_url(url):
    """
    Open a GitHub response.

    Args:
    - str: HTTPS URL

    Returns:
    - HTTPResponse
    """
    request = urllib.request.Request(url, headers={"User-Agent": "MinecraftLauncher-Updater",
                                                  "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(request, timeout=20)


def sha256(path):
    """
    Hash a file with SHA-256.

    Args:
    - Path: File path

    Returns:
    - str
    """
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def release_url(tag, name):
    """
    Build a release asset URL.

    Args:
    - str: Release tag
    - str: Name to use

    Returns:
    - str
    """
    return f"https://github.com/{REPOSITORY}/releases/download/{tag}/{name}"


def check_update():
    """
    Find an available packaged update and validate its manifest.

    Args:
    - None

    Returns:
    - tuple[str, str, str] | None
    """
    name = asset_name()
    if not getattr(sys, "frozen", False) or not BUILD_COMMIT or not name:
        return None
    with get_url(API) as response:
        release = json.load(response)
    tag = release.get("tag_name", "")
    match = re.fullmatch(r"build-([0-9a-f]{40})", tag)
    if not match or match[1] == BUILD_COMMIT or release.get("draft") or release.get("prerelease"):
        return None
    assets = {a["name"] for a in release.get("assets", [])}
    if name not in assets or "update-manifest.json" not in assets:
        raise ValueError("Release is missing update assets")
    with get_url(release_url(tag, "update-manifest.json")) as response:
        manifest = json.load(response)
    digest = manifest.get("files", {}).get(name, "")
    if manifest.get("commit") != match[1] or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid update manifest")
    return tag, name, digest


def stage_update(update=None):
    """
    Download and verify an available build.

    Args:
    - tuple | None: Result of the update check

    Returns:
    - tuple[Path, str] | None
    """
    if update is None:
        update = check_update()
    if update is None:
        return None
    tag, name, digest = update
    match = re.fullmatch(r"build-([0-9a-f]{40})", tag)
    if not match or name != asset_name() or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid update")
    target = Path(sys.executable).resolve()
    staged = target.with_name(f".{target.name}.{match[1]}.new")
    if staged.is_file() and sha256(staged) == digest:
        return staged, digest
    fd, temp = tempfile.mkstemp(prefix=".launcher-download-", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as out, get_url(release_url(tag, name)) as response:
            shutil.copyfileobj(response, out, length=1024 * 1024)
        if sha256(temp) != digest:
            raise ValueError("Update checksum mismatch")
        if os.name != "nt":
            os.chmod(temp, 0o755)
        os.replace(temp, staged)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return staged, digest


def independent_env():
    """
    Prepare an independent PyInstaller environment.

    Args:
    - None

    Returns:
    - dict
    """
    return {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}


def handoff(staged, digest):
    """
    Start the independent update helper.

    Args:
    - Path: Staged executable path
    - str | None: Expected file checksum

    Returns:
    - None
    """
    target = Path(sys.executable).resolve()
    helper_dir = Path(tempfile.mkdtemp(prefix="minecraft-launcher-update-"))
    helper = helper_dir / target.name
    shutil.copy2(target, helper)
    subprocess.Popen([str(helper), "--apply-update", str(target), str(staged), digest],
                     env=independent_env())


def replace_when_unlocked(staged, target, timeout=60):
    """Retry replacement while Windows is releasing the running executable."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            os.replace(staged, target)
            return
        except OSError as exc:
            # Windows may report access denied, sharing violation or lock violation.
            locked = isinstance(exc, PermissionError) or getattr(exc, "winerror", None) in (5, 32, 33)
            if not locked or time.monotonic() >= deadline:
                raise
            time.sleep(0.5)


def apply_update(target, staged, digest):
    """
    Replace the executable and restart it.

    Args:
    - Path: Destination path
    - Path: Staged executable path
    - str | None: Expected file checksum

    Returns:
    - None
    """
    target, staged = Path(target), Path(staged)
    log_dir = state_directory() / "updates"
    log_dir.mkdir(parents=True, exist_ok=True)
    backup = target.with_name(target.name + ".previous")
    replaced = False
    try:
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or sha256(staged) != digest:
            raise ValueError("Update checksum mismatch")
        if staged.parent.resolve() != target.parent.resolve() or staged == target:
            raise ValueError("Invalid update location")
        shutil.copy2(target, backup)
        replace_when_unlocked(staged, target)
        replaced = True
        subprocess.Popen([str(target)], env=independent_env())
    except Exception as exc:
        message = str(exc)
        if replaced and backup.exists():
            try:
                os.replace(backup, target)
            except OSError as rollback_error:
                message += f"\nRollback failed: {rollback_error}"
        try:
            (log_dir / "update.log").write_text(message, encoding="utf-8")
        except OSError:
            pass
        try:
            subprocess.Popen([str(target)], env=independent_env())
        except OSError:
            pass



def cleanup_previous():
    """
    Remove the backup after the packaged launcher starts.

    Args:
    - None

    Returns:
    - None
    """
    if not getattr(sys, "frozen", False):
        return
    target = Path(sys.executable).resolve()
    backup = target.with_name(target.name + ".previous")
    try:
        backup.unlink(missing_ok=True)
    except OSError as exc:
        log_check_error(exc)

def helper_main():
    """
    Handle update helper arguments.

    Args:
    - None

    Returns:
    - bool
    """
    if len(sys.argv) > 1 and sys.argv[1] == "--apply-update":
        if len(sys.argv) != 5:
            raise SystemExit(2)
        apply_update(*sys.argv[2:])
        return True
    return False


def log_check_error(error):
    """
    Record an update check error.

    Args:
    - Exception: Error to record

    Returns:
    - None
    """
    try:
        folder = state_directory() / "updates"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "check.log").write_text(str(error), encoding="utf-8")
    except OSError:
        pass
