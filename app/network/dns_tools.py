"""
JAKSO - DNS Operations
"""

import subprocess


def flush_dns() -> tuple[bool, str]:
    """Execute ipconfig /flushdns and return (success, message)."""
    try:
        res = subprocess.run(
            ["ipconfig", "/flushdns"],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        output = res.stdout.decode("cp1252", errors="replace").strip()
        success = (res.returncode == 0)
        return success, output if output else ("Caché de resolución DNS vaciada correctamente" if success else "Error al vaciar caché DNS")
    except Exception as e:
        return False, str(e)
