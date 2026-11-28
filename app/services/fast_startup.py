"""
JAKSO - Windows Fast Startup (Inicio Rápido) Controller
Safely manages the HiberbootEnabled registry setting without disabling system hibernation.
"""

import subprocess
import winreg
from app.utils.admin_check import is_admin


class FastStartup:
    """Manages Windows Fast Startup (HiberbootEnabled)."""

    REG_PATH = r"SYSTEM\CurrentControlSet\Control\Session Manager\Power"
    VAL_NAME = "HiberbootEnabled"

    @classmethod
    def get_status(cls) -> str:
        """
        Returns 'ACTIVADO', 'DESACTIVADO', or 'DESCONOCIDO'.
        """
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, cls.REG_PATH, 0, winreg.KEY_READ) as key:
                val, _ = winreg.QueryValueEx(key, cls.VAL_NAME)
                return "ACTIVADO" if val == 1 else "DESACTIVADO"
        except FileNotFoundError:
            # If value doesn't exist, Windows default is typically enabled
            return "ACTIVADO"
        except Exception:
            return "DESCONOCIDO"

    @classmethod
    def set_status(cls, enable: bool) -> tuple[bool, str]:
        """
        Enables or disables Fast Startup by modifying HiberbootEnabled.
        Does NOT disable full system hibernation.
        Requires administrator privileges.
        """
        if not is_admin():
            return False, "Se requieren permisos de administrador para modificar la configuración de Inicio Rápido."

        desired_val = 1 if enable else 0
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, cls.REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, cls.VAL_NAME, 0, winreg.REG_DWORD, desired_val)

            # Verify the change
            new_status = cls.get_status()
            expected = "ACTIVADO" if enable else "DESACTIVADO"
            if new_status == expected:
                action_text = "activado" if enable else "desactivado"
                return True, f"Inicio rápido de Windows {action_text} exitosamente. Los cambios tendrán efecto tras el próximo reinicio o apagado completo."
            else:
                return False, "No se pudo verificar el nuevo valor en el Registro de Windows."
        except PermissionError:
            # Fallback to PowerShell elevated set
            ps_cmd = f"Set-ItemProperty -Path 'HKLM:\\{cls.REG_PATH}' -Name '{cls.VAL_NAME}' -Value {desired_val} -Type DWord -Force"
            try:
                res = subprocess.run(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                if res.returncode == 0:
                    action_text = "activado" if enable else "desactivado"
                    return True, f"Inicio rápido de Windows {action_text} exitosamente."
                return False, res.stderr.strip() or "Error de permisos al escribir en el Registro."
            except Exception as e:
                return False, str(e)
        except Exception as e:
            return False, str(e)

