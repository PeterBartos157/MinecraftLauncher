"""Stop a process started by this launcher."""
import os
import subprocess


def hidden_console_options():
    """Suppress the console window for Windows child processes."""
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def stop_process(process):
    """
    Stop a launcher-owned process.

    Args:
    - Popen: Owned process handle

    Returns:
    - None
    """
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)
