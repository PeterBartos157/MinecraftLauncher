# Offline Minecraft Launcher

A Python desktop launcher for Minecraft Java Edition on Ubuntu/Linux and Windows. The fixed 1200×800 window features an original pixel landscape and a bottom launch bar.

## Run

Use Python 3.12 or newer. On Ubuntu, install Tk if needed with `sudo apt install python3-tk`. Install the Python dependencies, then run

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

On Windows use `py -3 -m pip install -r requirements.txt` and `py -3 main.py`.

## Launch bar

Enter an offline username in the left field. Its arrow opens saved usernames and commands to save or remove the current name. Playing saves the entered name automatically only when no usernames are saved yet. Otherwise, use Save current username to add a name. You can save up to five usernames. Remove one before adding a sixth. Usernames must contain 3–30 letters, digits or underscores.

Click the version button to open the modal version library overlay inside the launcher. Releases are shown by default. Switch to snapshots, historical versions, modded versions, all versions or installed versions using the menu. Search supports Ctrl+A, Ctrl+C, Ctrl+V and Ctrl+X. Select an installed version or install an available version from Mojang. Reinstall re-downloads the official version metadata and client after confirmation. Shared libraries and assets are reused when present, and saves are kept. Delete removes only the selected version directory after confirmation. Shared assets and saves remain.

Refresh catalog fetches the latest [Mojang version manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json). It does not install versions. The catalog is cached for offline use. Very old versions may have unsupported metadata.

## Fabric and shaderpacks

Choose **Modded** in the version library to browse Fabric versions that match the
Mojang catalog. Install a version to download the matching vanilla client and the
latest stable Fabric Loader. Select it to reveal **Mods folder** and **Shaderpacks
folder** below the version button.

Place compatible Fabric mod JARs in the mods folder. For shaders, install a
compatible Fabric build of Iris and its required dependencies (such as Sodium)
in the mods folder, then place shaderpack ZIPs in the shaderpacks folder. Choose
the shaderpack in Iris's in-game settings. These mods and shaderpacks are supplied
by the user and are not downloaded automatically.

Each Fabric Minecraft version has its own game directory under
`launcher-instances/fabric-<version>/` inside the Minecraft directory. Saves,
settings, mods and shaderpacks in these directories are separate from vanilla
and from other Fabric versions. Deleting a version leaves its instance data intact.

## Running game

After launch, the button changes to **Close game** and the session card shows the process ID (PID). The launcher retains the Java process handle on Windows and Linux and watches for its exit. Close game asks for confirmation because terminating Minecraft can lose unsaved progress. Closing the launcher offers to leave Minecraft running.

## Java and files

On Enter the game, the launcher checks the Java major version required by the selected version. It searches private runtimes, Minecraft's runtime directory, JAVA_HOME and PATH. If no matching Java is found, it downloads a SHA-256-verified Eclipse Temurin JRE for the current supported OS and architecture. This requires internet access. It does not change system Java or PATH.

The launcher reuses `~/.minecraft` on Linux and `%APPDATA%\.minecraft` on Windows, including saves and settings. Launcher profiles, cached catalog, private Java, extracted natives and game logs live under `~/.local/share/offline-minecraft-launcher/` on Linux (or XDG_DATA_HOME) and `%LOCALAPPDATA%\OfflineMinecraftLauncher` on Windows.

## Offline play

The launcher generates the standard offline UUID from the name. Single-player and servers configured for offline authentication can work. Official authenticated servers require a licensed account and authentication.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Launch scripts

From the source folder run `./run.sh` on Linux or `.\run.ps1` in PowerShell. These run `main.py` with the installed Python interpreter.

## Standalone builds and automatic updates

Every push to `main` runs tests and builds Windows and Linux x64 executables with PyInstaller. The [release workflow](.github/workflows/release.yml) publishes successful builds as GitHub Releases tagged with the commit SHA. GitHub Actions needs permission to write repository contents and create releases.

Download the executable for your platform from [Releases](https://github.com/PeterBartos157/MinecraftLauncher/releases). On Linux, run `chmod +x MinecraftLauncher-linux` before starting it. Put the executable in a folder you can write to.

The packaged launcher checks the latest release on startup and compares its embedded commit SHA. If an update is available, it asks whether to install it. Choosing Yes downloads the matching executable, verifies its SHA-256 against the release manifest, and restarts when idle. Choosing No keeps the current version. Updates are deferred while Minecraft is running. A separate helper replaces the executable and temporarily keeps a `.previous` backup. The new launcher removes it after starting successfully. Update errors are logged in the launcher's data directory under `updates/`. The checksum verifies download integrity using the repository's published manifest. Releases are not code-signed.

The source scripts and Git checkouts do not self-modify. Update a clean development checkout with `git pull --ff-only`. The first standalone version containing the updater must be downloaded manually from Releases.

## Linux taskbar title and icon

The window title is `APP_TITLE` in `launcher/desktop.py`. The window class is
`APP_CLASS` is Tk's title-cased class and `APP_ID` is the desktop entry ID.
Replace `app.png` to change the window icon and `app.ico` for the
Windows executable icon. Rebuild the release after changing these files.

On Linux, move the executable to its permanent location, then run

```bash
chmod +x MinecraftLauncher-linux
./MinecraftLauncher-linux --install-desktop
```

Packaged Linux builds also register the desktop entry automatically at startup.
This creates a per-user desktop entry and icon. Launch **Minecraft Launcher**
from the application menu to use the matching taskbar identity. Rerun the
command if you move the executable. For source runs, use
`python3 main.py --install-desktop`.

## Windows verification

GitHub Actions runs the unit tests on Windows and Linux, builds both executables,
and starts the Windows executable in a smoke test before publishing. Pull requests
to `main` run checks without publishing.

To test a downloaded Windows build locally in PowerShell, run

```powershell
$report = Join-Path $env:TEMP "launcher-smoke.txt"
$p = Start-Process .\MinecraftLauncher-windows.exe `
    -ArgumentList "--smoke-test `"$report`"" -Wait -PassThru
$p.ExitCode
Get-Content $report
```

Exit code 0 means the packaged interface initialized. Also test a real game
launch on Windows, including Java installation, version downloads, closing the
game, and updating from an older release.

### Launcher backgrounds

Place WebP, PNG or JPEG images in the `background/` directory. The launcher
starts on a random image, advances every 15 seconds and loops through the list.
Use the translucent Prev and Next buttons to switch images immediately. Portrait images are
centered over a blurred background. The release workflow embeds the directory
in the standalone executable, so users do not need a separate image folder.
