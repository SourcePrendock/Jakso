"""
JAKSO - Admin Privilege Utilities
"""

import ctypes
import sys
import os


def is_admin() -> bool:
    """Check if the current process has administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except (AttributeError, OSError):
        return False


def request_admin_restart():
    """Restart the application with admin privileges via UAC prompt."""
    if is_admin():
        return True

    try:
        script = os.path.abspath(sys.argv[0])
        params = " ".join(sys.argv[1:])

        if getattr(sys, 'frozen', False):
            executable = sys.executable
            result = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", executable, params, None, 1
            )
        else:
            result = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, f'"{script}" {params}', None, 1
            )

        if result > 32:
            sys.exit(0)
        return False
    except Exception:
        return False


def run_as_admin(command: str, wait: bool = True) -> tuple[int, str, str]:
    """
    Run a command with admin privileges.
    Returns (return_code, stdout, stderr).
    """
    import subprocess

    if is_admin():
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return -1, "", "Operation timed out"
        except Exception as e:
            return -1, "", str(e)
    else:
        return -1, "", "Administrator privileges required"

