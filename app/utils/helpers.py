"""
JAKSO - General Utility Helpers
"""

import os
import platform
import subprocess
import re
from datetime import datetime


def get_windows_version() -> dict:
    """Get Windows version information."""
    info = {
        "edition": "",
        "version": "",
        "build": "",
        "architecture": platform.machine(),
    }
    try:
        result = subprocess.run(
            ["cmd", "/c", "ver"],
            stdin=subprocess.DEVNULL,
                capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        ver_str = result.stdout.decode("cp1252", errors="replace").strip()
        match = re.search(r'\[.*?(\d+\.\d+\.\d+\.\d+)\]', ver_str)
        if match:
            info["build"] = match.group(1)
    except Exception:
        pass

    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_OperatingSystem).Caption"],
            stdin=subprocess.DEVNULL,
                capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        info["edition"] = result.stdout.decode("utf-8", errors="replace").strip()
    except Exception:
        info["edition"] = platform.platform()

    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion').DisplayVersion"],
            stdin=subprocess.DEVNULL,
                capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        info["version"] = result.stdout.decode("utf-8", errors="replace").strip()
    except Exception:
        pass

    return info


def format_bytes(size_bytes: int) -> str:
    """Format bytes to human-readable string."""
    if size_bytes == 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    return f"{size:.1f} {units[i]}"


def format_duration(seconds: float) -> str:
    """Format seconds into human-readable duration."""
    if seconds < 60:
        return f"{seconds:.0f}s"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    if minutes < 60:
        return f"{minutes}m {secs}s"
    hours = int(minutes // 60)
    mins = int(minutes % 60)
    return f"{hours}h {mins}m {secs}s"


def expand_env_path(path: str) -> str:
    """Expand environment variables in path."""
    return os.path.expandvars(path)


def safe_remove_file(filepath: str) -> bool:
    """Safely remove a file, returning True if successful."""
    try:
        if os.path.isfile(filepath):
            os.remove(filepath)
            return True
    except (PermissionError, OSError):
        pass
    return False


def safe_remove_dir_contents(dirpath: str) -> tuple[int, int, int]:
    """
    Safely remove contents of a directory.
    Returns (files_removed, files_failed, bytes_freed).
    """
    removed = 0
    failed = 0
    freed = 0
    dirpath = expand_env_path(dirpath)

    if not os.path.isdir(dirpath):
        return 0, 0, 0

    for root, dirs, files in os.walk(dirpath, topdown=False):
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                size = os.path.getsize(fpath)
                os.remove(fpath)
                removed += 1
                freed += size
            except (PermissionError, OSError):
                failed += 1
        for dname in dirs:
            dpath = os.path.join(root, dname)
            try:
                os.rmdir(dpath)
            except (PermissionError, OSError):
                pass

    return removed, failed, freed


def run_powershell(command: str, timeout: int = 120) -> tuple[int, str, str]:
    """Run a PowerShell command and return (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
            stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


def run_cmd(command: str, timeout: int = 120) -> tuple[int, str, str]:
    """Run a CMD command and return (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            command, shell=True,
            stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


def get_timestamp() -> str:
    """Get current timestamp string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_device_name() -> str:
    """Get computer name."""
    return platform.node()

