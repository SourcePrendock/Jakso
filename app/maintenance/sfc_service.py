"""
JAKSO - SFC (System File Checker) Service
Executes sfc /scannow, interprets results, and extracts CBS log summaries when needed.
"""

import subprocess
import re
from app.utils.admin_check import is_admin


class SfcService:
    """Manages execution of System File Checker (sfc /scannow)."""

    STATUS_NO_INTEGRITY_VIOLATIONS = "NO_VIOLATIONS"
    STATUS_REPAIRED = "REPAIRED"
    STATUS_NOT_REPAIRED = "NOT_REPAIRED"
    STATUS_ERROR = "ERROR"

    @classmethod
    def scan_now(cls, progress_callback=None) -> dict:
        """
        Executes sfc /scannow.
        Captures live progress (e.g. 'Beginning verification phase of system scan... Verification 50% complete').
        Returns structured dictionary with parsed status.
        """
        if not is_admin():
            return {
                "success": False,
                "status_code": cls.STATUS_ERROR,
                "message": "Se requieren permisos de administrador para ejecutar el Comprobador de Archivos de Sistema (SFC).",
                "raw_output": ""
            }

        cmd = ["sfc", "/scannow"]
        raw_lines = []
        last_pct = 0

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            for line in process.stdout:
                raw_lines.append(line)
                clean_line = line.strip()

                # Look for progress percentage: e.g. "Verification 45% complete" or "45% completado"
                pct_match = re.search(r'(\d+)%', clean_line)
                if pct_match and progress_callback:
                    try:
                        pct = int(pct_match.group(1))
                        if pct != last_pct:
                            last_pct = pct
                            progress_callback(pct, clean_line)
                    except ValueError:
                        pass
                elif progress_callback and clean_line:
                    progress_callback(last_pct, clean_line)

            process.wait()
            output = "".join(raw_lines)
            ret_code = process.returncode

            # Interpret SFC output:
            # 1. No integrity violations found
            if "did not find any integrity violations" in output or "no encontró ninguna infracción" in output:
                return {
                    "success": True,
                    "status_code": cls.STATUS_NO_INTEGRITY_VIOLATIONS,
                    "message": "Protección de recursos de Windows no encontró ninguna infracción de integridad en los archivos del sistema.",
                    "raw_output": output
                }
            # 2. Found corrupt files and successfully repaired them
            elif "found corrupt files and successfully repaired them" in output or "encontró archivos dañados y los reparó" in output:
                return {
                    "success": True,
                    "status_code": cls.STATUS_REPAIRED,
                    "message": "Protección de recursos de Windows encontró archivos dañados y los reparó correctamente.",
                    "raw_output": output
                }
            # 3. Found corrupt files but was unable to fix some of them
            elif "found corrupt files but was unable to fix" in output or "no pudo reparar algunos de ellos" in output:
                return {
                    "success": False,
                    "status_code": cls.STATUS_NOT_REPAIRED,
                    "message": "Protección de recursos de Windows encontró archivos dañados pero no pudo reparar algunos de ellos. Se recomienda ejecutar DISM RestoreHealth.",
                    "raw_output": output
                }
            elif ret_code == 0:
                return {
                    "success": True,
                    "status_code": cls.STATUS_NO_INTEGRITY_VIOLATIONS,
                    "message": "Comprobación del sistema completada exitosamente.",
                    "raw_output": output
                }
            else:
                return {
                    "success": False,
                    "status_code": cls.STATUS_ERROR,
                    "message": f"SFC finalizó con código {ret_code}.",
                    "raw_output": output
                }
        except Exception as e:
            return {
                "success": False,
                "status_code": cls.STATUS_ERROR,
                "message": str(e),
                "raw_output": ""
            }

