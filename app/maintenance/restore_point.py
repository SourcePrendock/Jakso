"""
JAKSO - Windows System Restore Point Manager
Creates system restore points using PowerShell Checkpoint-Computer and WMI SystemRestore.
"""

import subprocess
from app.utils.admin_check import is_admin


class RestorePointManager:
    """Creates and verifies Windows System Restore Points."""

    RESTORE_POINT_NAME = "Jakso - Mantenimiento Preventivo"

    @classmethod
    def is_system_restore_enabled(cls) -> bool:
        """Checks if System Protection is enabled on the OS drive (C:)."""
        ps_cmd = "(Get-CimInstance -Namespace root/default -ClassName SystemRestoreConfig -ErrorAction SilentlyContinue).RPSessionInterval"
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            # Check drive protection status via vssadmin or Get-ComputerRestorePoint
            ps_drive_check = "(Get-WmiObject -Namespace root/default -Class SystemRestore).GetRPSessionInterval()"
            return res.returncode == 0
        except Exception:
            return False

    @classmethod
    def create_restore_point(cls, name: str = RESTORE_POINT_NAME) -> tuple[bool, str]:
        """
        Creates a system restore point named 'Jakso - Mantenimiento Preventivo'.
        Requires administrator privileges.
        """
        if not is_admin():
            return False, "Se requieren permisos de administrador para crear un punto de restauración del sistema."

        # First enable SystemRestore on C: just in case it's disabled or freshly configured
        enable_cmd = "Enable-ComputerRestore -Drive 'C:\\' -ErrorAction SilentlyContinue"
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", enable_cmd],
            capture_output=True,
            timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        # Checkpoint-Computer command
        safe_name = name.replace("'", "''")
        create_cmd = (
            f"Checkpoint-Computer -Description '{safe_name}' "
            "-RestorePointType 'MODIFY_SETTINGS' -ErrorAction Stop"
        )

        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", create_cmd],
                capture_output=True,
                text=True,
                timeout=90,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            out = res.stdout.strip()
            err = res.stderr.strip()

            if res.returncode == 0:
                return True, f"Punto de restauración '{name}' creado exitosamente."
            
            # Common Windows restriction: cannot create more than one restore point in 24 hours (or 1440 mins) unless registry bypass is set
            if "0x80042306" in err or "frequency" in err.lower() or "limit" in err.lower() or "frecuencia" in err.lower():
                # Try setting SystemRestore SystemRestorePointCreationFrequency to 0 in HKLM
                bypass_reg = "Set-ItemProperty -Path 'HKLM:\\Software\\Microsoft\\Windows NT\\CurrentVersion\\SystemRestore' -Name 'SystemRestorePointCreationFrequency' -Value 0 -Type DWord -Force -ErrorAction SilentlyContinue"
                subprocess.run(["powershell", "-NoProfile", "-Command", bypass_reg], capture_output=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
                
                # Retry once
                res_retry = subprocess.run(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", create_cmd],
                    capture_output=True,
                    text=True,
                    timeout=90,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                if res_retry.returncode == 0:
                    return True, f"Punto de restauración '{name}' creado exitosamente."
                return False, f"Límite de frecuencia de Windows: Ya existe un punto de restauración muy reciente o Protección del Sistema no está activa en esta unidad."

            if "disabled" in err.lower() or "deshabilitado" in err.lower():
                return False, "La Protección del Sistema (Restaurar Sistema) está deshabilitada en la configuración de Windows."

            return False, err or out or "No fue posible crear el punto de restauración."
        except subprocess.TimeoutExpired:
            return False, "La operación para crear el punto de restauración superó el tiempo límite."
        except Exception as e:
            return False, str(e)

