"""Provide Minecraft paths, metadata and launch arguments."""

import hashlib
import uuid
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
from pathlib import Path


from .processes import hidden_console_options


def game_directory():
    """
    Locate the Minecraft directory.

    Args:
    - None

    Returns:
    - Path
    """
    if os.name == "nt":
        return Path(os.environ["APPDATA"]) / ".minecraft"
    return Path.home() / ".minecraft"


def state_directory():
    """
    Locate launcher data.

    Args:
    - None

    Returns:
    - Path
    """
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "OfflineMinecraftLauncher"
    return Path(os.environ.get("XDG_DATA_HOME",
        Path.home() / ".local/share")) / "offline-minecraft-launcher"


def read_json(path):
    """
    Read a JSON file.

    Args:
    - Path: File path

    Returns:
    - dict
    """
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    """
    Write JSON atomically.

    Args:
    - Path: File path
    - dict: Metadata or JSON data

    Returns:
    - None
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(path)


def versions(root):
    """
    List locally installed versions.

    Args:
    - Path: Minecraft directory

    Returns:
    - list[str]
    """
    folder = root / "versions"
    if not folder.is_dir():
        return []
    return sorted(
        (
            p.name for p in folder.iterdir()
            if p.is_dir()
            and not (p / ".launcher-installing").exists()
            and (p / (p.name + ".json")).is_file()
            and (p / (p.name + ".jar")).is_file()
        ),
        reverse=True,
    )


MAX_USERNAME_LENGTH = 30


def valid_name(name):
    """
    Validate an offline username.

    Args:
    - str: Name to use

    Returns:
    - bool
    """
    return 3 <= len(name) <= MAX_USERNAME_LENGTH and bool(re.fullmatch(r"[A-Za-z0-9_]+", name))


def offline_uuid(name):
    """
    Generate an offline player UUID.

    Args:
    - str: Name to use

    Returns:
    - str
    """
    digest = hashlib.md5(("OfflinePlayer:" + name).encode("utf-8")).digest()
    return str(uuid.UUID(bytes=digest, version=3))


def remember_name(names, name):
    """
    Move a username to the front.

    Args:
    - list[str]: Saved usernames
    - str: Name to use

    Returns:
    - list[str]
    """
    return ([name] + [n for n in names if n != name])[:5]


def os_name():
    """
    Return the Minecraft OS identifier.

    Args:
    - None

    Returns:
    - str
    """
    return "windows" if os.name == "nt" else "linux"


def allowed(item):
    """
    Evaluate metadata platform rules.

    Args:
    - dict: Metadata rule object

    Returns:
    - bool
    """
    rules = item.get("rules")
    if not rules:
        return True
    result = False
    for rule in rules:
        target = rule.get("os", {})
        matches = not target.get("name") or target["name"] == os_name()
        arch = target.get("arch")
        if arch:
            machine = platform.machine().lower()
            matches &= arch in ({"amd64", "x86_64", "x64"} if machine in ("amd64",
                "x86_64") else {machine})
        if target.get("version"):
            matches &= bool(re.search(target["version"], platform.version()))
        if rule.get("features"):
            matches &= all(not value for value in rule["features"].values())
        if matches:
            result = rule["action"] == "allow"
    return result


def expand_args(items, values):
    """
    Expand launch argument placeholders.

    Args:
    - list: Argument templates
    - dict: Placeholder values

    Returns:
    - list[str]
    """
    result = []
    for item in items:
        if isinstance(item, dict):
            if not allowed(item):
                continue
            item = item["value"]
        for arg in item if isinstance(item, list) else [item]:
            def replace(match):
                """
                Resolve a launch placeholder.

                Args:
                - Match: Regex match

                Returns:
                - str
                """
                key = match.group(1)
                if key not in values:
                    raise ValueError(f"Unsupported launch variable: {key}")
                return str(values[key])
            result.append(re.sub(r"\$\{([^}]+)\}", replace, arg))
    return result


def metadata(root, version):
    """
    Read local version metadata.

    Args:
    - Path: Minecraft directory
    - str: Minecraft version ID

    Returns:
    - dict
    """
    if not version or Path(version).name != version or "/" in version or "\\" in version:
        raise ValueError("Invalid version")
    data = read_json(root / "versions" / version / (version + ".json"))
    if data.get("inheritsFrom"):
        raise ValueError("Unresolved inherited versions are not supported.")
    return data


def required_java(data):
    """
    Read the required Java version.

    Args:
    - dict: Metadata or JSON data

    Returns:
    - int
    """
    return int(data.get("javaVersion", {}).get("majorVersion", 8))


def java_major(executable):
    """
    Detect a Java major version.

    Args:
    - Path | str: Java executable

    Returns:
    - int | None
    """
    try:
        proc = subprocess.run([str(executable), "-version"], capture_output=True, text=True,
            timeout=15, **hidden_console_options())
        match = re.search(r'(?:version\s+"|openjdk\s+)(\d+)(?:\.(\d+))?', proc.stderr + proc.stdout)
        if proc.returncode or not match:
            return None
        return int(match[2]) if match[1] == "1" and match[2] else int(match[1])
    except (OSError, subprocess.SubprocessError):
        return None


def find_java(root, state, major):
    """
    Locate a matching Java runtime.

    Args:
    - Path: Minecraft directory
    - Path: Launcher data directory
    - int: Java major version

    Returns:
    - Path | None
    """
    exe = "java.exe" if os.name == "nt" else "java"
    candidates = []
    for base in (state / "java", root / "runtime"):
        if base.is_dir():
            candidates.extend(base.rglob("bin/" + exe))
    if os.environ.get("JAVA_HOME"):
        candidates.append(Path(os.environ["JAVA_HOME"]) / "bin" / exe)
    system = shutil.which(exe)
    if system:
        candidates.append(Path(system))
    for candidate in candidates:
        # Use the requested major to avoid incompatible newer JVM flags.
        if java_major(candidate) == major:
            return candidate
    return None


def library_artifacts(data):
    """
    Yield platform library downloads.

    Args:
    - dict: Metadata or JSON data

    Returns:
    - Iterator[tuple]
    """
    for lib in data.get("libraries", []):
        if not allowed(lib):
            continue
        downloads = lib.get("downloads", {})
        artifact = downloads.get("artifact")
        if artifact:
            yield artifact, False
        native = lib.get("natives", {}).get(os_name())
        if native:
            native = native.replace("${arch}",
                "64" if platform.architecture()[0] == "64bit" else "32")
            classifier = downloads.get("classifiers", {}).get(native)
            if classifier:
                yield classifier, True


def launch_command(root, state, version, name, java):
    """
    Build the Java launch command.

    Args:
    - Path: Minecraft directory
    - Path: Launcher data directory
    - str: Minecraft version ID
    - str: Name to use
    - Path: Java executable path

    Returns:
    - list[str]
    """
    if not valid_name(name):
        raise ValueError("Username must contain 3–30 letters, digits or underscores.")
    data = metadata(root, version)
    native_dir = state / "natives" / version
    native_dir.mkdir(parents=True, exist_ok=True)
    classpath = []
    for artifact, _ in library_artifacts(data):
        path = safe_path(root / "libraries", artifact["path"])
        if not path.is_file():
            raise FileNotFoundError(f"Missing library: {path}")
        classpath.append(str(path))
    jar = root / "versions" / version / (version + ".jar")
    if not jar.is_file():
        raise FileNotFoundError(jar)
    classpath.append(str(jar))
    # pylint: disable=C0415
    from .fabric import instance_directory
    game_dir = instance_directory(root, version, data)
    game_dir.mkdir(parents=True, exist_ok=True)
    if data.get("_launcherFabric"):
        (game_dir / "mods").mkdir(exist_ok=True)
        (game_dir / "shaderpacks").mkdir(exist_ok=True)
    values = {
        "auth_player_name": name, "version_name": version,
        "game_directory": str(game_dir), "assets_root": str(root / "assets"),
        "game_assets": str(root / "assets"), "assets_index_name": data.get("assetIndex",
            {}).get("id", data.get("assets", "")),
        "auth_uuid": offline_uuid(name), "auth_access_token": "0", "auth_session": "0",
        "clientid": "0", "auth_xuid": "0", "user_type": "legacy",
            "version_type": data.get("type", "release"),
        "user_properties": "{}", "natives_directory": str(native_dir),
        "launcher_name": "PythonOfflineLauncher", "launcher_version": "1.0",
        "classpath": os.pathsep.join(classpath), "classpath_separator": os.pathsep,
        "library_directory": str(root / "libraries"),
        "path": str(root / "assets/log_configs" / data.get("logging", {}).get("client",
            {}).get("file", {}).get("id", "")),
    }
    args = data.get("arguments", {})
    jvm = expand_args(args.get("jvm", []), values)
    if not jvm:
        jvm = ["-Djava.library.path=" + str(native_dir), "-cp", values["classpath"]]
    logging = data.get("logging", {}).get("client", {})
    if logging.get("argument"):
        jvm.extend(expand_args([logging["argument"]], values))
    game = expand_args(args.get("game", []),
        values) if args else expand_args(shlex.split(data.get("minecraftArguments", "")), values)
    return [str(java), *jvm, data["mainClass"], *game]


def safe_path(base, relative):
    """
    Resolve a path within its directory.

    Args:
    - Path: Allowed parent directory
    - str: Relative file path

    Returns:
    - Path
    """
    path = (base / relative).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError("Unsafe metadata path")
    return path
