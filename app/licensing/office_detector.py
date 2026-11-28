"""
JAKSO - Microsoft Office License Detector
Detects Office installations via WMI SoftwareLicensingProduct and ospp.vbs.
"""

import subprocess
import json
import os


class OfficeDetector:
    """Detects and reports Microsoft Office license information."""

    _cached: dict | None = None

    @classmethod
    def detect(cls, force_refresh: bool = False) -> dict:
        if cls._cached is not None and not force_refresh:
            return cls._cached
        result = cls._detect_via_wmi()
        if not result.get("found"):
            result = cls._detect_via_ospp()
        cls._cached = result
        return result

    @classmethod
    def _detect_via_wmi(cls) -> dict:
        """Query SoftwareLicensingProduct for Office entries."""
        try:
            ps_cmd = (
                "Get-CimInstance SoftwareLicensingProduct "
                "-Filter \"Name LIKE 'Office%'\" "
                "-ErrorAction SilentlyContinue | "
                "Where-Object {$_.LicenseStatus -ne $null} | "
                "Select-Object Name, LicenseStatus, Description, PartialProductKey, GracePeriodRemaining | "
                "ConvertTo-Json -Depth 3 -Compress"
            )
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
                capture_output=True, timeout=20,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            raw = res.stdout.decode("utf-8", errors="replace").strip()
            if not raw or raw == "null":
                return {"found": False}

            data = json.loads(raw)
            items = [data] if isinstance(data, dict) else data
            if not items:
                return {"found": False}

            license_status_map = {
                0: "Sin Licencia", 1: "Licenciado (Activo)", 2: "OOBGrace",
                3: "OOTGrace", 4: "Sin Clave de Producto",
                5: "Notificacion", 6: "ExtendedGrace"
            }

            for item in items:
                ls = item.get("LicenseStatus", 0)
                name = str(item.get("Name") or "Microsoft Office")
                desc = str(item.get("Description") or "")
                partial = str(item.get("PartialProductKey") or "")
                if not partial:
                    continue  # Skip items without a product key

                channel = "Desconocido"
                dl = desc.lower()
                if "volume" in dl or "kms" in dl:
                    channel = "Volume / KMS"
                elif "retail" in dl:
                    channel = "Retail"
                elif "oem" in dl:
                    channel = "OEM"
                elif "subscription" in dl or "365" in name:
                    channel = "Microsoft 365 / Suscripcion"

                grace = item.get("GracePeriodRemaining", 0) or 0
                expiry = "Permanente" if grace == 0 else f"{grace // 1440} dias restantes"

                return {
                    "found": True,
                    "product_name": name,
                    "activation_status": license_status_map.get(ls, f"Codigo {ls}"),
                    "channel": channel,
                    "description": desc[:120] if desc else "No disponible",
                    "partial_key": f"XXXXX-XXXXX-XXXXX-XXXXX-{partial}" if partial else "No disponible",
                    "expiration": expiry,
                    "source": "WMI"
                }
        except Exception:
            pass
        return {"found": False}

    @classmethod
    def _detect_via_ospp(cls) -> dict:
        """Fallback: run ospp.vbs if found."""
        ospp_paths = [
            r"C:\Program Files\Microsoft Office\Office16\ospp.vbs",
            r"C:\Program Files (x86)\Microsoft Office\Office16\ospp.vbs",
            r"C:\Program Files\Microsoft Office\root\Office16\ospp.vbs",
        ]
        for path in ospp_paths:
            if os.path.exists(path):
                try:
                    res = subprocess.run(
                        ["cscript", "//nologo", path, "/dstatus"],
                        capture_output=True, timeout=15,
                        creationflags=subprocess.CREATE_NO_WINDOW
                    )
                    output = res.stdout.decode("cp1252", errors="replace")
                    if "LICENSE NAME" in output or "PRODUCT ID" in output:
                        lines = output.splitlines()
                        name_line = next((l for l in lines if "LICENSE NAME" in l), "")
                        status_line = next((l for l in lines if "LICENSE STATUS" in l), "")
                        channel = "Volume / KMS" if "KMS" in output else ("Retail" if "RETAIL" in output else "Desconocido")
                        return {
                            "found": True,
                            "product_name": name_line.split(":")[-1].strip() if ":" in name_line else "Microsoft Office",
                            "activation_status": status_line.split(":")[-1].strip() if ":" in status_line else "Desconocido",
                            "channel": channel,
                            "description": "Detectado via ospp.vbs",
                            "partial_key": "No disponible",
                            "expiration": "No disponible",
                            "source": "ospp.vbs"
                        }
                except Exception:
                    pass
        return {"found": False}
