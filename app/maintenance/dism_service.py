"""
JAKSO - DISM (Deployment Image Servicing and Management) Service
Executes ScanHealth and RestoreHealth, parsing real Windows output and status codes.
"""

import subprocess
import re
from app.utils.admin_check import is_admin


class DismService:
    """Manages execution of DISM image integrity operations."""

    @staticmethod
    def _execute_dism_command(action_arg: str, progress_callback=None) -> dict:
        """
        Executes DISM /Online /Cleanup-Image /{action_arg}
        Captures live progress lines like '[===== 20.0% =====]'.
        """
        if not is_admin():
            return {
                "success": False,
                "exit_code": -1,
                "message": "Se requieren permisos de administrador para ejecutar DISM.",
                "raw_output": ""
            }

        cmd = ["DISM", "/Online", "/Cleanup-Image", f"/{action_arg}"]
        raw_lines = []
        last_percent = 0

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
                
                # Check for progress percentage in DISM output
                # e.g.: "[===== 20.0% =====]" or "[ 20.0% ]"
                match = re.search(r'\[\s*={0,}\s*([\d\.]+)%\s*={0,}\s*\]', clean_line)
                if match and progress_callback:
                    try:
                        pct = int(float(match.group(1)))
                        if pct != last_percent:
                            last_percent = pct
                            progress_callback(pct, clean_line)
                    except ValueError:
                        pass
                elif progress_callback and clean_line:
                    progress_callback(last_percent, clean_line)

            process.wait()
            output = "".join(raw_lines)
            ret_code = process.returncode

            # Interpret result
            success = (ret_code == 0)
            message = ""

            if "No component store corruption detected" in output or "No se detectaron daños" in output:
                message = "No se detectaron daños en el almacén de componentes de Windows."
                success = True
            elif "The component store is repairable" in output or "El almacén de componentes se puede reparar" in output:
                message = "Se detectaron daños en la imagen pero es posible repararlos mediante RestoreHealth."
                success = True
            elif "The restore operation completed successfully" in output or "La operación de restauración se completó correctamente" in output:
                message = "La imagen de Windows fue reparada exitosamente."
                success = True
            elif ret_code == 0:
                message = "Operación de DISM completada exitosamente."
            else:
                message = f"DISM finalizó con código de error {ret_code}."

            return {
                "success": success,
                "exit_code": ret_code,
                "message": message,
                "raw_output": output
            }
        except Exception as e:
            return {
                "success": False,
                "exit_code": -1,
                "message": str(e),
                "raw_output": ""
            }

    @classmethod
    def scan_health(cls, progress_callback=None) -> dict:
        """Runs DISM /Online /Cleanup-Image /ScanHealth."""
        return cls._execute_dism_command("ScanHealth", progress_callback)

    @classmethod
    def restore_health(cls, progress_callback=None) -> dict:
        """Runs DISM /Online /Cleanup-Image /RestoreHealth."""
        return cls._execute_dism_command("RestoreHealth", progress_callback)

