"""
JAKSO - Windows Licensing and Diagnostics
Detects Windows edition, activation status, license channel (OEM/RETAIL/VOLUME: KMS/MAK),
expiration date and product description without storing or revealing full keys.
"""

import subprocess
import re
import platform
from app.utils.helpers import get_windows_version


class LicenseDetector:
    """Diagnoses Windows licensing and activation."""

    _cached_license = None

    @staticmethod
    def _run_slmgr(param: str, timeout: int = 20) -> str:
        """Run slmgr.vbs with specified parameter via cscript."""
        cmd = f"cscript //nologo C:\\Windows\\System32\\slmgr.vbs {param}"
        try:
            res = subprocess.run(
                cmd,
                shell=True,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            # Decode using system default/cp1252/latin1 with error replacement
            return res.stdout.decode("cp1252", errors="replace").strip()
        except Exception:
            return ""

    @classmethod
    def detect(cls, force_refresh: bool = False) -> dict:
        """
        Detect Windows license details.
        Returns dictionary with complete information.
        """
        if cls._cached_license is not None and not force_refresh:
            return cls._cached_license

        win_ver = get_windows_version()
        
        info = {
            "edition": win_ver.get("edition") or "Windows",
            "version": win_ver.get("version") or "No Disponible",
            "build": win_ver.get("build") or platform.version(),
            "activation_status": "DESCONOCIDO",
            "license_type": "DESCONOCIDO",
            "product_description": "No Disponible",
            "expiration_date": "No Aplicable (Permanente)",
            "is_permanent": False,
            "partial_key": "No Disponible",
            "extended_details": ""
        }

        # 1. Check expiration and basic activation via /xpr
        xpr_output = cls._run_slmgr("/xpr")
        if xpr_output:
            xpr_lower = xpr_output.lower()
            if "permanently activated" in xpr_lower or "activado permanentemente" in xpr_lower:
                info["activation_status"] = "Activado"
                info["is_permanent"] = True
                info["expiration_date"] = "Permanente"
            elif "will expire" in xpr_lower or "expirar" in xpr_lower:
                info["activation_status"] = "Activado (Temporal)"
                info["is_permanent"] = False
                # Try to extract expiration date
                match = re.search(r'(\d{1,2}/\d{1,2}/\d{2,4}\s+[\d:apm\.\s]+)', xpr_output, re.IGNORECASE)
                if match:
                    info["expiration_date"] = match.group(1).strip()
            elif "notification mode" in xpr_lower or "notificación" in xpr_lower or "not activated" in xpr_lower or "no activado" in xpr_lower:
                info["activation_status"] = "No Activado"
                info["license_type"] = "SIN LICENCIA / NO ACTIVADO"
                info["expiration_date"] = "Sin Licencia"

        # 2. Detailed information via /dlv
        dlv_output = cls._run_slmgr("/dlv")
        if dlv_output:
            info["extended_details"] = dlv_output
            
            # Name
            name_match = re.search(r'Name:\s*([^\r\n]+)', dlv_output)
            if name_match:
                raw_name = name_match.group(1).strip()
                if "Windows" in raw_name:
                    info["edition"] = raw_name

            # Description
            desc_match = re.search(r'Description:\s*([^\r\n]+)', dlv_output)
            if desc_match:
                info["product_description"] = desc_match.group(1).strip()

            # Partial Key (only last 5 chars, completely safe)
            key_match = re.search(r'Partial Product Key:\s*([A-Za-z0-9]{5})', dlv_output)
            if key_match:
                info["partial_key"] = f"***** - ***** - ***** - ***** - {key_match.group(1).upper()}"

            # License Status
            status_match = re.search(r'License Status:\s*([^\r\n]+)', dlv_output)
            if status_match:
                raw_status = status_match.group(1).strip().lower()
                if "licensed" in raw_status or "con licencia" in raw_status:
                    info["activation_status"] = "Con Licencia (Activado)"
                elif "initial grace" in raw_status or "grace period" in raw_status or "gracia" in raw_status:
                    info["activation_status"] = "Período de Gracia"
                elif "notification" in raw_status:
                    info["activation_status"] = "Modo Notificación (No Activado)"
                    info["license_type"] = "SIN LICENCIA / NO ACTIVADO"

            # Product Key Channel & Classification
            channel_match = re.search(r'Product Key Channel:\s*([^\r\n]+)', dlv_output)
            channel_str = channel_match.group(1).strip() if channel_match else ""
            desc_str = info["product_description"].upper()

            full_license_text = f"{channel_str} {desc_str}".upper()

            if "OEM" in full_license_text:
                info["license_type"] = "OEM"
            elif "RETAIL" in full_license_text:
                info["license_type"] = "RETAIL"
            elif "VOLUME:GVLK" in full_license_text or "KMS" in full_license_text or "VOLUME_KMS" in full_license_text:
                info["license_type"] = "VOLUME: KMS"
            elif "VOLUME:MAK" in full_license_text or "MAK" in full_license_text or "VOLUME_MAK" in full_license_text:
                info["license_type"] = "MAK"
            elif "VOLUME" in full_license_text:
                info["license_type"] = "VOLUME"
            elif info["activation_status"] in ["No Activado", "Modo Notificación (No Activado)"]:
                info["license_type"] = "SIN LICENCIA / NO ACTIVADO"
            else:
                info["license_type"] = "DESCONOCIDO"

        cls._cached_license = info
        return info
