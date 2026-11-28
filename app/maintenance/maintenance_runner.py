"""
JAKSO - Complete Preventive Maintenance Runner
Orchestrates sequential execution of all preventive maintenance tasks in background thread:
1. Check admin privileges
2. Create system restore point
3. Clean temporary files
4. Clean safe system caches
5. Empty recycle bin (if confirmed)
6. DISM ScanHealth
7. DISM RestoreHealth (if needed/scheduled)
8. SFC /scannow
9. Compile comprehensive final report
"""

import time
from app.utils.workers import BaseWorker
from app.utils.admin_check import is_admin
from app.utils.activity_log import ActivityLog
from app.maintenance.restore_point import RestorePointManager
from app.maintenance.temp_cleaner import TempCleaner
from app.maintenance.recycle_bin import RecycleBinManager
from app.maintenance.dism_service import DismService
from app.maintenance.sfc_service import SfcService


class MaintenanceRunner(BaseWorker):
    """Executes the full sequential maintenance pipeline with real-time feedback."""

    def __init__(self, empty_bin_authorized: bool = False, parent=None):
        super().__init__(parent)
        self.empty_bin_authorized = empty_bin_authorized
        self.start_time = 0.0
        self.report = {
            "start_time": "",
            "total_duration_seconds": 0,
            "steps": [],
            "all_passed": True,
            "summary_text": ""
        }

    def execute(self):
        self.start_time = time.time()
        self.report["start_time"] = time.strftime("%Y-%m-%d %H:%M:%S")
        logger = ActivityLog()

        total_steps = 8
        current_step_num = 0

        # Helper to report step
        def log_step(name: str, success: bool, detail: str, duration: float = 0):
            step_info = {
                "name": name,
                "success": success,
                "detail": detail,
                "duration": round(duration, 1)
            }
            self.report["steps"].append(step_info)
            if not success:
                self.report["all_passed"] = False
            self.emit_step(name, success, detail)
            logger.log(
                operation=f"Mantenimiento - {name}",
                result="OK" if success else "ERROR",
                detail=detail,
                duration=duration,
                error="" if success else detail
            )

        # ----------------------------------------------------
        # PASO 1: Comprobar permisos administrativos
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 1/8: Verificando permisos administrativos...")
        t0 = time.time()
        
        has_admin = is_admin()
        dur = time.time() - t0
        if not has_admin:
            log_step("Verificación de Permisos", False, "No se poseen privilegios de Administrador. Algunas tareas de DISM/SFC pueden requerir elevación.", dur)
        else:
            log_step("Verificación de Permisos", True, "Permisos de Administrador confirmados.", dur)

        if self.is_cancelled():
            return self.report

        # ----------------------------------------------------
        # PASO 2: Crear punto de restauración
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 2/8: Creando punto de restauración del sistema...")
        t0 = time.time()
        
        ok_rp, msg_rp = RestorePointManager.create_restore_point()
        dur = time.time() - t0
        log_step("Punto de Restauración", ok_rp, msg_rp, dur)

        if self.is_cancelled():
            return self.report

        # ----------------------------------------------------
        # PASO 3: Limpiar archivos temporales
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 3/8: Limpiando archivos temporales seguros...")
        t0 = time.time()
        
        temp_res = TempCleaner.clean_selected(["user_temp", "windows_temp", "local_app_temp"])
        dur = time.time() - t0
        detail_temp = f"Liberados {temp_res['total_freed_str']} ({temp_res['total_files_deleted']} archivos eliminados, {temp_res['total_skipped']} en uso)."
        log_step("Archivos Temporales", True, detail_temp, dur)

        if self.is_cancelled():
            return self.report

        # ----------------------------------------------------
        # PASO 4: Limpiar cachés seguras
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 4/8: Limpiando cachés seguras del sistema...")
        t0 = time.time()
        
        cache_res = TempCleaner.clean_selected(["update_cache", "inet_cache", "error_reporting"])
        dur = time.time() - t0
        detail_cache = f"Liberados {cache_res['total_freed_str']} ({cache_res['total_files_deleted']} elementos limpiados)."
        log_step("Cachés Seguras", True, detail_cache, dur)

        if self.is_cancelled():
            return self.report

        # ----------------------------------------------------
        # PASO 5: Vaciar papelera de reciclaje
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 5/8: Vaciando papelera de reciclaje...")
        t0 = time.time()
        
        if self.empty_bin_authorized:
            ok_bin, msg_bin = RecycleBinManager.empty_bin()
            dur = time.time() - t0
            log_step("Papelera de Reciclaje", ok_bin, msg_bin, dur)
        else:
            dur = time.time() - t0
            log_step("Papelera de Reciclaje", True, "Omitido por configuración del usuario.", dur)

        if self.is_cancelled():
            return self.report

        # ----------------------------------------------------
        # PASO 6: DISM ScanHealth
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 6/8: Ejecutando DISM ScanHealth...")
        t0 = time.time()

        def dism_scan_cb(sub_pct, line):
            self.emit_progress(pct, f"Paso 6/8: DISM ScanHealth ({sub_pct}%)...")

        dism_scan_res = DismService.scan_health(progress_callback=dism_scan_cb)
        dur = time.time() - t0
        log_step("DISM ScanHealth", dism_scan_res["success"], dism_scan_res["message"], dur)

        if self.is_cancelled():
            return self.report

        # ----------------------------------------------------
        # PASO 7: DISM RestoreHealth
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 7/8: Ejecutando DISM RestoreHealth...")
        t0 = time.time()

        def dism_rest_cb(sub_pct, line):
            self.emit_progress(pct, f"Paso 7/8: DISM RestoreHealth ({sub_pct}%)...")

        dism_rest_res = DismService.restore_health(progress_callback=dism_rest_cb)
        dur = time.time() - t0
        log_step("DISM RestoreHealth", dism_rest_res["success"], dism_rest_res["message"], dur)

        if self.is_cancelled():
            return self.report

        # ----------------------------------------------------
        # PASO 8: SFC /scannow
        # ----------------------------------------------------
        current_step_num += 1
        pct = int((current_step_num / total_steps) * 100)
        self.emit_progress(pct, "Paso 8/8: Ejecutando Comprobador de Archivos (SFC)...")
        t0 = time.time()

        def sfc_cb(sub_pct, line):
            self.emit_progress(pct, f"Paso 8/8: SFC scannow ({sub_pct}%)...")

        sfc_res = SfcService.scan_now(progress_callback=sfc_cb)
        dur = time.time() - t0
        log_step("SFC scannow", sfc_res["success"], sfc_res["message"], dur)

        # Finalize report
        total_dur = time.time() - self.start_time
        self.report["total_duration_seconds"] = round(total_dur, 1)
        self.emit_progress(100, "Mantenimiento preventivo completo finalizado.")
        return self.report

