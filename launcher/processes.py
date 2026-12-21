"""Stop a process started by this launcher."""
import subprocess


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
