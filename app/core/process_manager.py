"""
JAKSO - Process Manager Core
Retrieves live processes, CPU/RAM usage, and provides protected termination functionality.
"""

import psutil
from app.config.constants import PROTECTED_PROCESSES
from app.utils.helpers import format_bytes


class ProcessManager:
    """Manages system process listing, filtering, and safe termination."""

    @classmethod
    def get_processes(cls, sort_by: str = "memory", reverse: bool = True) -> list[dict]:
        """
        Retrieves list of active processes.
        sort_by: 'memory', 'cpu', 'name', 'pid'
        """
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'status', 'memory_info', 'cpu_percent']):
            try:
                info = p.info
                name = info['name'] or "Desconocido"
                pid = info['pid']

                mem_bytes = info['memory_info'].rss if info.get('memory_info') else 0
                cpu = info.get('cpu_percent') or 0.0
                status = info.get('status') or "running"

                is_protected = (pid <= 4) or (name in PROTECTED_PROCESSES)

                procs.append({
                    "pid": pid,
                    "name": name,
                    "cpu_percent": round(cpu, 1),
                    "memory_bytes": mem_bytes,
                    "memory_str": format_bytes(mem_bytes),
                    "status": status,
                    "is_protected": is_protected
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # Sort
        if sort_by == "cpu":
            procs.sort(key=lambda x: x["cpu_percent"], reverse=reverse)
        elif sort_by == "name":
            procs.sort(key=lambda x: x["name"].lower(), reverse=reverse)
        elif sort_by == "pid":
            procs.sort(key=lambda x: x["pid"], reverse=reverse)
        else: # memory
            procs.sort(key=lambda x: x["memory_bytes"], reverse=reverse)

        return procs

    @classmethod
    def terminate_process(cls, pid: int) -> tuple[bool, str]:
        """
        Terminates a process by PID after checking critical system protection.
        """
        if pid <= 4:
            return False, "Operación denegada: Este es un proceso esencial del núcleo de Windows."

        try:
            proc = psutil.Process(pid)
            pname = proc.name()
            if pname in PROTECTED_PROCESSES:
                return False, f"Operación denegada: '{pname}' es un proceso protegido del sistema."

            proc.terminate()
            proc.wait(timeout=3)
            return True, f"Proceso '{pname}' (PID: {pid}) finalizado exitosamente."
        except psutil.TimeoutExpired:
            try:
                proc.kill()
                return True, f"Proceso '{pname}' (PID: {pid}) forzado a cerrar."
            except Exception as e:
                return False, str(e)
        except psutil.NoSuchProcess:
            return True, "El proceso ya no se encuentra en ejecución."
        except psutil.AccessDenied:
            return False, "Acceso denegado. Se requieren permisos de administrador para finalizar este proceso."
        except Exception as e:
            return False, str(e)

