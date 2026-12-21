"""Configure the launcher window and Linux desktop entry."""
import os
import shutil
import sys
import tkinter as tk
from pathlib import Path

# Tk title-cases the class, while the application name preserves its spelling.
APP_ID = "MinecraftLauncher"
APP_CLASS = "Minecraftlauncher"
APP_TITLE = "Minecraft Launcher"


def resource_path(name):
    """
    Locate a bundled or source resource.

    Args:
    - str: Resource filename

    Returns:
    - Path
    """
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / name


def configure_window(window):
    """
    Set the launcher title and window icon.

    Args:
    - Tk: Root window

    Returns:
    - None
    """
    window.title(APP_TITLE)
    window.launcher_icon = tk.PhotoImage(master=window, file=str(resource_path("app.png")))
    window.iconphoto(True, window.launcher_icon)


def desktop_quote(value):
    """
    Quote one desktop entry command argument.

    Args:
    - str: Command argument

    Returns:
    - str
    """
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    escaped = escaped.replace("`", "\\`").replace("$", "\\$").replace("%", "%%")
    return '"' + escaped + '"'


def install_desktop():
    """
    Install a per-user Linux desktop entry and icon.

    Args:
    - None

    Returns:
    - Path
    """
    if not sys.platform.startswith("linux"):
        raise RuntimeError("Desktop entry installation is available on Linux.")
    data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    icons = data / "icons/hicolor/256x256/apps"
    applications = data / "applications"
    icons.mkdir(parents=True, exist_ok=True)
    applications.mkdir(parents=True, exist_ok=True)
    icon = icons / "minecraft-offline-launcher.png"
    shutil.copyfile(resource_path("app.png"), icon)
    command = [Path(sys.executable).resolve()]
    if not getattr(sys, "frozen", False):
        command.append(resource_path("main.py"))
    executable = " ".join(desktop_quote(part) for part in command)
    entry = applications / f"{APP_ID}.desktop"
    legacy = applications / "minecraft-launcher.desktop"
    if legacy.is_file():
        old = legacy.read_text(encoding="utf-8")
        old_classes = (f"StartupWMClass={APP_CLASS}", f"StartupWMClass={APP_ID}")
        if any(value in old for value in old_classes) and "minecraft-offline-launcher.png" in old:
            legacy.unlink()
    entry.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={APP_TITLE}\n"
        "Comment=Offline Minecraft Java launcher\n"
        f"Exec={executable}\n"
        f"Icon={icon}\n"
        f"StartupWMClass={APP_CLASS}\n"
        "Terminal=false\n"
        "Categories=Game;\n",
        encoding="utf-8",
    )
    return entry
