"""
JAKSO - Network Adapter Manager
Lists physical network adapters and manages their restart/reset.
"""

import subprocess
import json


class AdapterManager:
    """Manages physical network adapters."""

    @staticmethod
    def _run_ps_json(cmd: str):
        full_cmd = f"powershell -NoProfile -ExecutionPolicy Bypass -Command \"{cmd} | ConvertTo-Json -Depth 2 -Compress\""
        try:
            res = subprocess.run(
                full_cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode == 0 and res.stdout.strip():
                return json.loads(res.stdout.strip())
        except Exception:
            pass
        return None

    @classmethod
    def get_physical_adapters(cls) -> list[dict]:
        """Returns list of physical Ethernet and Wi-Fi adapters."""
        adapters = []
        ps_cmd = "Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Select-Object Name, InterfaceDescription, Status, MacAddress, LinkSpeed"
        data = cls._run_ps_json(ps_cmd)
        if data:
            raw_list = [data] if isinstance(data, dict) else data
            for a in raw_list:
                name = str(a.get("Name") or "").strip()
                desc = str(a.get("InterfaceDescription") or "").strip()
                status = str(a.get("Status") or "Desconocido").strip()
                mac = str(a.get("MacAddress") or "Sin MAC").strip()
                speed = str(a.get("LinkSpeed") or "No Disponible").strip()
                
                # Filter virtuals
                low_desc = desc.lower()
                if any(v in low_desc for v in ["virtual", "vpn", "hyper-v", "vmware", "virtualbox", "wsl"]):
                    continue

                adapter_type = "Wi-Fi" if ("wi-fi" in desc.lower() or "wireless" in desc.lower() or "wi-fi" in name.lower()) else "Ethernet"

                adapters.append({
                    "name": name,
                    "description": desc,
                    "status": status,
                    "mac": mac,
                    "speed": speed,
                    "type": adapter_type
                })
        return adapters

    @classmethod
    def restart_adapter(cls, adapter_name: str) -> tuple[bool, str]:
        """Restarts an adapter using Restart-NetAdapter or Disable/Enable."""
        safe_name = adapter_name.replace("'", "''")
        cmd = f"Restart-NetAdapter -Name '{safe_name}' -Confirm:$false"
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd],
                capture_output=True,
                text=True,
                timeout=25,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode == 0:
                return True, f"Adaptador '{adapter_name}' reiniciado correctamente."
            else:
                # Try fallback Disable then Enable
                fallback_cmd = f"Disable-NetAdapter -Name '{safe_name}' -Confirm:$false; Start-Sleep -Seconds 2; Enable-NetAdapter -Name '{safe_name}' -Confirm:$false"
                res_fb = subprocess.run(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", fallback_cmd],
                    capture_output=True,
                    text=True,
                    timeout=25,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                if res_fb.returncode == 0:
                    return True, f"Adaptador '{adapter_name}' reiniciado correctamente (vía Disable/Enable)."
                return False, res.stderr.strip() or res_fb.stderr.strip() or "Error al reiniciar el adaptador (se requieren permisos de administrador)."
        except Exception as e:
            return False, str(e)

