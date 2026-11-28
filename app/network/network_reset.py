"""
JAKSO - Network Reset and Repair Operations
Executes network stack resets, IP renewals, and system network repairs.
"""

import subprocess
from app.utils.admin_check import is_admin


class NetworkReset:
    """Provides methods for repairing and resetting network components."""

    @staticmethod
    def _run_cmd(cmd: str, timeout: int = 30) -> tuple[bool, str]:
        try:
            res = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            out = (res.stdout.decode("cp1252", errors="replace") + "\n" + res.stderr.decode("cp1252", errors="replace")).strip()
            return (res.returncode == 0), out
        except Exception as e:
            return False, str(e)

    @classmethod
    def reset_winsock(cls) -> tuple[bool, str, bool]:
        """
        Executes 'netsh winsock reset'.
        Returns (success, output, requires_restart).
        """
        if not is_admin():
            return False, "Se requieren permisos de administrador para restablecer el catálogo Winsock.", False

        success, output = cls._run_cmd("netsh winsock reset")
        return success, output, True

    @classmethod
    def reset_tcpip(cls) -> tuple[bool, str, bool]:
        """
        Executes 'netsh int ip reset'.
        Returns (success, output, requires_restart).
        """
        if not is_admin():
            return False, "Se requieren permisos de administrador para restablecer la pila TCP/IP.", False

        success, output = cls._run_cmd("netsh int ip reset")
        return success, output, True

    @classmethod
    def release_ip(cls) -> tuple[bool, str, bool]:
        """Executes 'ipconfig /release'."""
        success, output = cls._run_cmd("ipconfig /release", timeout=15)
        return success, output, False

    @classmethod
    def renew_ip(cls) -> tuple[bool, str, bool]:
        """Executes 'ipconfig /renew'."""
        success, output = cls._run_cmd("ipconfig /renew", timeout=25)
        return success, output, False

    @classmethod
    def execute_complete_stack_reset(cls) -> dict:
        """
        Runs the full sequence:
        1. flushdns
        2. release IP
        3. netsh winsock reset
        4. netsh int ip reset
        5. renew IP
        Returns structured results of each step.
        """
        results = []
        requires_restart = False

        # 1. Flush DNS
        s1, o1 = cls._run_cmd("ipconfig /flushdns")
        results.append({"step": "Limpieza de caché DNS", "success": s1, "output": o1})

        # 2. Release IP
        s2, o2 = cls.release_ip()
        results.append({"step": "Liberación de dirección IP (ipconfig /release)", "success": s2, "output": o2})

        # 3. Winsock Reset
        s3, o3, r3 = cls.reset_winsock()
        results.append({"step": "Restablecimiento de catálogo Winsock", "success": s3, "output": o3})
        if r3:
            requires_restart = True

        # 4. TCP/IP Reset
        s4, o4, r4 = cls.reset_tcpip()
        results.append({"step": "Restablecimiento de protocolo TCP/IP", "success": s4, "output": o4})
        if r4:
            requires_restart = True

        # 5. Renew IP
        s5, o5, _ = cls.renew_ip()
        results.append({"step": "Renovación de dirección IP (ipconfig /renew)", "success": s5, "output": o5})

        all_ok = all(r["success"] for r in results)
        return {
            "success": all_ok,
            "requires_restart": requires_restart,
            "steps": results
        }

    @classmethod
    def launch_windows_native_network_reset(cls):
        """Opens Windows Settings native Network Reset page."""
        subprocess.run(
            ["explorer.exe", "ms-settings:network-status"],
            creationflags=subprocess.CREATE_NO_WINDOW
        )
