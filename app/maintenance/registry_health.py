"""
JAKSO - Conservative Registry Health and Sanitization
Scans for safe, orphan references in HKCU (MUICache missing binaries, stale uninstall strings).
Always creates a full .reg backup prior to making changes. Never modifies HKLM core keys.
"""

import os
import winreg
import subprocess
from datetime import datetime
from app.config.settings_manager import SettingsManager


class RegistryHealth:
    """Safe, non-destructive registry hygiene inspector and cleaner."""

    @classmethod
    def backup_registry(cls, key_path: str = r"HKCU\Software", output_file: str = "") -> tuple[bool, str]:
        """Creates a .reg backup file using reg.exe export."""
        if not output_file:
            settings = SettingsManager()
            backup_dir = os.path.join(settings.config_dir, "backups")
            os.makedirs(backup_dir, exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = os.path.join(backup_dir, f"RegistryBackup_{ts}.reg")

        cmd = f'reg export "{key_path}" "{output_file}" /y'
        try:
            res = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode == 0 and os.path.exists(output_file):
                return True, output_file
            return False, res.stderr.strip() or "Error al exportar respaldo del registro."
        except Exception as e:
            return False, str(e)

    @classmethod
    def scan(cls) -> list[dict]:
        """
        Scans for safe, orphaned user registry entries:
        1. HKCU MUICache references to non-existent .exe files
        2. HKCU Uninstall entries pointing to deleted executable paths
        """
        issues = []

        # 1. Check MUICache for dead executable references
        mui_paths = [
            r"Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache"
        ]

        for mui_sub in mui_paths:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, mui_sub, 0, winreg.KEY_READ) as key:
                    index = 0
                    while True:
                        try:
                            val_name, val_data, _ = winreg.EnumValue(key, index)
                            index += 1

                            # If value name is a path to an .exe or .ApplicationCompany
                            clean_path = val_name.split(".ApplicationCompany")[0].split(".FriendlyAppName")[0].strip('"')
                            if clean_path.lower().endswith(".exe") and ":" in clean_path:
                                if not os.path.exists(clean_path):
                                    issues.append({
                                        "id": f"mui_{index}",
                                        "root": "HKCU",
                                        "key": mui_sub,
                                        "value_name": val_name,
                                        "category": "Caché de Aplicaciones Obsoleta (MuiCache)",
                                        "detail": f"Ruta inexistente: {clean_path}",
                                        "target_path": clean_path
                                    })
                        except OSError:
                            break
            except Exception:
                pass

        # 2. Check HKCU Uninstall keys pointing to deleted files
        uninst_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, uninst_path, 0, winreg.KEY_READ) as key:
                sub_idx = 0
                while True:
                    try:
                        sub_name = winreg.EnumKey(key, sub_idx)
                        sub_idx += 1
                        full_sub = f"{uninst_path}\\{sub_name}"

                        try:
                            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, full_sub, 0, winreg.KEY_READ) as app_key:
                                try:
                                    loc, _ = winreg.QueryValueEx(app_key, "InstallLocation")
                                    if loc and len(loc) > 3 and not os.path.exists(loc):
                                        disp_name, _ = winreg.QueryValueEx(app_key, "DisplayName")
                                        issues.append({
                                            "id": f"uninst_{sub_idx}",
                                            "root": "HKCU",
                                            "key": full_sub,
                                            "value_name": "InstallLocation",
                                            "category": "Desinstalador de Usuario Huérfano",
                                            "detail": f"{disp_name or sub_name} - Directorio no encontrado: {loc}",
                                            "target_path": loc
                                        })
                                except FileNotFoundError:
                                    pass
                        except Exception:
                            continue
                    except OSError:
                        break
        except Exception:
            pass

        return issues

    @classmethod
    def fix_issues(cls, issues_to_fix: list[dict]) -> tuple[int, int, str]:
        """
        Removes selected orphaned values after verifying backup.
        Returns (fixed_count, error_count, backup_path).
        """
        # Create backup first
        ok_backup, backup_path = cls.backup_registry()
        if not ok_backup:
            return 0, len(issues_to_fix), "Fallo al crear la copia de seguridad. Operación cancelada por seguridad."

        fixed = 0
        errors = 0

        for item in issues_to_fix:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, item["key"], 0, winreg.KEY_SET_VALUE) as key:
                    winreg.DeleteValue(key, item["value_name"])
                    fixed += 1
            except Exception:
                errors += 1

        return fixed, errors, backup_path

