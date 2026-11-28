"""
JAKSO - Quick Maintenance Runner
Fast maintenance sequence: restore point, temps, caches, registry orphans, recycle bin.
No DISM, no SFC. Completes in 15-45 seconds.
"""

import time
from PySide6.QtCore import QThread, Signal, QObject

from app.maintenance.temp_cleaner import TempCleaner
from app.maintenance.recycle_bin import RecycleBinManager
from app.maintenance.registry_health import RegistryHealth
from app.maintenance.restore_point import RestorePointManager
from app.utils.admin_check import is_admin
from app.utils.activity_log import ActivityLog


class QuickRunnerSignals(QObject):
    progress = Signal(int, str)
    step_completed = Signal(str, bool, str)
    result = Signal(dict)
    cancelled = Signal()


class QuickMaintenanceRunner(QThread):
    """Fast maintenance runner: restore point + temps + caches + registry + recycle bin."""

    def __init__(self, empty_bin_authorized: bool = False, parent=None):
        super().__init__(parent)
        self.signals = QuickRunnerSignals()
        self.empty_bin_authorized = empty_bin_authorized
        self._cancel_requested = False
        self.logger = ActivityLog()

    def cancel(self):
        self._cancel_requested = True

    def run(self):
        start_time = time.time()
        results = []

        def emit(pct, msg):
            self.signals.progress.emit(pct, msg)

        def done(name, ok, detail):
            results.append({"name": name, "success": ok, "detail": detail})
            self.signals.step_completed.emit(name, ok, detail)

        # Step 1: Restore point
        emit(5, "Creando punto de restauracion...")
        try:
            if is_admin():
                ok, msg = RestorePointManager.create_restore_point("Jakso - Mantenimiento Rapido")
                done("Punto de Restauracion", ok, msg)
            else:
                done("Punto de Restauracion", False, "Sin permisos de administrador - omitido")
        except Exception as e:
            done("Punto de Restauracion", False, str(e))

        if self._cancel_requested:
            self.signals.cancelled.emit()
            return

        # Step 2: User + system temps
        emit(25, "Limpiando archivos temporales...")
        try:
            res = TempCleaner.clean_selected(["user_temp", "windows_temp", "local_app_temp"])
            done("Limpieza de Temporales", True,
                 f"Liberados {res['total_freed_str']} ({res['total_files_deleted']} archivos)")
        except Exception as e:
            done("Limpieza de Temporales", False, str(e))

        if self._cancel_requested:
            self.signals.cancelled.emit()
            return

        # Step 3: Safe caches
        emit(50, "Limpiando caches seguras...")
        try:
            res = TempCleaner.clean_selected(["inet_cache", "update_cache", "error_reporting", "thumb_cache"])
            done("Limpieza de Caches", True,
                 f"Liberados {res['total_freed_str']} ({res['total_files_deleted']} archivos)")
        except Exception as e:
            done("Limpieza de Caches", False, str(e))

        if self._cancel_requested:
            self.signals.cancelled.emit()
            return

        # Step 4: Registry orphan cleanup
        emit(72, "Analizando entradas huerfanas del registro...")
        try:
            issues = RegistryHealth.scan()
            if issues:
                fixed, errors, bpath = RegistryHealth.fix_issues(issues)
                done("Saneamiento de Registro", True, f"Corregidos: {fixed}, backup: {bpath}")
            else:
                done("Saneamiento de Registro", True, "Sin entradas huerfanas detectadas")
        except Exception as e:
            done("Saneamiento de Registro", False, str(e))

        if self._cancel_requested:
            self.signals.cancelled.emit()
            return

        # Step 5: Recycle bin
        emit(88, "Verificando papelera de reciclaje...")
        if self.empty_bin_authorized:
            try:
                info = RecycleBinManager.get_info()
                if info.get("item_count", 0) > 0:
                    ok, msg = RecycleBinManager.empty_bin()
                    done("Vaciar Papelera", ok, msg)
                else:
                    done("Vaciar Papelera", True, "La papelera ya estaba vacia")
            except Exception as e:
                done("Vaciar Papelera", False, str(e))
        else:
            done("Vaciar Papelera", True, "Omitida (no autorizada)")

        emit(100, "Mantenimiento rapido completado!")

        total_time = round(time.time() - start_time, 1)
        all_passed = all(r["success"] for r in results)
        report = {
            "steps": results,
            "all_passed": all_passed,
            "total_duration_seconds": total_time,
            "mode": "quick"
        }
        try:
            self.logger.log("Mantenimiento Rapido", "OK" if all_passed else "ADVERTENCIA",
                            f"Completado en {total_time}s. Pasos: {len(results)}")
        except Exception:
            pass
        self.signals.result.emit(report)
