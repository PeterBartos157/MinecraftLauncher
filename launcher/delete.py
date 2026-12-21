"""Remove only a selected local version directory."""
import shutil
from pathlib import Path


def delete_version(root, version):
    """
    Delete one local version directory.

    Args:
    - Path: Minecraft directory
    - str: Minecraft version ID

    Returns:
    - None
    """
    if not version or version in (".",
        "..") or Path(version).name != version or "/" in version or "\\" in version:
        raise ValueError("Invalid version identifier")
    base = root / "versions"
    folder = base / version
    if folder.is_symlink() or folder.is_junction() or folder.resolve().parent != base.resolve():
        raise ValueError("Refusing to delete a linked version directory")
    if not folder.is_dir():
        raise FileNotFoundError(folder)
    shutil.rmtree(folder)
