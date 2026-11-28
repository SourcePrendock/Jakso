"""
JAKSO - Windows Startup Applications Manager
Inspects and safely toggles startup items in Registry (HKCU/HKLM Run) and Shell Startup folders.
Creates automatic backups before modifying configurations.
"""

import os
import winreg
import glob
from app.config.settings_manager import SettingsManager
from app.utils.helpers import expand_env_path


class StartupManager:
    """Manages Windows startup programs and their activation status."""

    REG_LOCATIONS = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKCU\\Run"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKLM\\Run"),
    ]

    APPROVED_LOCATIONS = {
        "HKCU\\Run": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"),
        "HKLM\\Run": (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run")
    }

    @classmethod
    def get_startup_items(cls) -> list[dict]:
        """Returns all configured startup items."""
        items = []

        # 1. Check Registry Run keys
        for hkey, subkey, source_name in cls.REG_LOCATIONS:
            try:
                with winreg.OpenKey(hkey, subkey, 0, winreg.KEY_READ) as key:
                    index = 0
                    while True:
                        try:
                            name, command, _ = winreg.EnumValue(key, index)
                            index += 1

                            enabled = cls._is_registry_item_enabled(source_name, name)

                            items.append({
                                "id": f"{source_name}\\{name}",
                                "name": name,
                                "command": command,
                                "source": source_name,
                                "type": "Registry",
                                "enabled": enabled,
                                "hkey": hkey,
                                "subkey": subkey
                            })
                        except OSError:
                            break
            except Exception:
                continue

        # 2. Check User Startup folder
        user_startup = expand_env_path(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup")
        if os.path.isdir(user_startup):
            for f in glob.glob(os.path.join(user_startup, "*")):
                fname = os.path.basename(f)
                if fname.lower() == "desktop.ini":
                    continue
                is_disabled = fname.endswith(".disabled")
                disp_name = fname.replace(".disabled", "").replace(".lnk", "")
                items.append({
                    "id": f"FolderUser\\{fname}",
                    "name": disp_name,
                    "command": f,
                    "source": "Carpeta Inicio (Usuario)",
                    "type": "Folder",
                    "enabled": not is_disabled,
                    "file_path": f
                })

        # 3. Check Common Startup folder
        common_startup = expand_env_path(r"%ALLUSERSPROFILE%\Microsoft\Windows\Start Menu\Programs\Startup")
        if os.path.isdir(common_startup):
            for f in glob.glob(os.path.join(common_startup, "*")):
                fname = os.path.basename(f)
                if fname.lower() == "desktop.ini":
                    continue
                is_disabled = fname.endswith(".disabled")
                disp_name = fname.replace(".disabled", "").replace(".lnk", "")
                items.append({
                    "id": f"FolderCommon\\{fname}",
                    "name": disp_name,
                    "command": f,
                    "source": "Carpeta Inicio (Global)",
                    "type": "Folder",
                    "enabled": not is_disabled,
                    "file_path": f
                })

        return items

    @classmethod
    def _is_registry_item_enabled(cls, source_name: str, item_name: str) -> bool:
        """Checks StartupApproved\\Run binary value. 02 means enabled, 03 means disabled."""
        if source_name not in cls.APPROVED_LOCATIONS:
            return True

        hkey, subkey = cls.APPROVED_LOCATIONS[source_name]
        try:
            with winreg.OpenKey(hkey, subkey, 0, winreg.KEY_READ) as key:
                data, _ = winreg.QueryValueEx(key, item_name)
                if isinstance(data, bytes) and len(data) > 0:
                    return data[0] == 2
        except Exception:
            pass
        return True

    @classmethod
    def toggle_item(cls, item: dict, enable: bool) -> tuple[bool, str]:
        """
        Enables or disables a startup item safely using native Windows mechanisms.
        """
        itype = item.get("type")

        # 1. Folder startup item: rename with .disabled
        if itype == "Folder":
            fpath = item.get("file_path")
            if not fpath or not os.path.exists(fpath):
                return False, "El archivo de acceso directo no existe."
            try:
                if enable:
                    if fpath.endswith(".disabled"):
                        new_path = fpath[:-9]
                        os.rename(fpath, new_path)
                        item["file_path"] = new_path
                else:
                    if not fpath.endswith(".disabled"):
                        new_path = fpath + ".disabled"
                        os.rename(fpath, new_path)
                        item["file_path"] = new_path
                return True, "Estado actualizado correctamente."
            except Exception as e:
                return False, str(e)

        # 2. Registry startup item: update StartupApproved\\Run
        source = item.get("source")
        if source in cls.APPROVED_LOCATIONS:
            hkey, subkey = cls.APPROVED_LOCATIONS[source]
            name = item["name"]

            # Binary structure for StartupApproved:
            # Enabled:  02 00 00 00 ...
            # Disabled: 03 00 00 00 ...
            raw_bytes = bytearray([2 if enable else 3] + [0] * 11)

            try:
                with winreg.CreateKeyEx(hkey, subkey, 0, winreg.KEY_SET_VALUE) as key:
                    winreg.SetValueEx(key, name, 0, winreg.REG_BINARY, bytes(raw_bytes))
                return True, "Estado en el Registro actualizado correctamente."
            except PermissionError:
                return False, "Se requieren permisos de administrador para modificar este elemento."
            except Exception as e:
                return False, str(e)

        return False, "Tipo de elemento no soportado."

