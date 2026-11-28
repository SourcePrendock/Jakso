"""
JAKSO - Protection and Maintenance Page (Refactored)
Profiles:
1. Mantenimiento Preventivo Completo (Restore Point + Clean + DISM + SFC)
2. Mantenimiento Rápido (Restore Point + Temps/Caches + Registry + Empty Bin)
3. Limpieza y Restablecimiento de Navegadores (Chrome, Brave, Edge, Opera, Opera GX, Firefox)
4. Herramientas Individuales de Ejecución Puntual
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
    QScrollArea, QFrame, QMessageBox, QCheckBox, QTextEdit,
    QProgressBar, QPushButton, QGroupBox
)
from PySide6.QtCore import Qt, QTimer, QThread, QObject, Signal

from app.config.constants import Colors
from app.ui.widgets.base_widgets import (
    Card, ActionCard, PrimaryButton, DangerButton, SuccessButton,
    SectionHeader, StatusBadge
)
from app.maintenance.restore_point import RestorePointManager
from app.maintenance.temp_cleaner import TempCleaner
from app.maintenance.recycle_bin import RecycleBinManager
from app.maintenance.registry_health import RegistryHealth
from app.maintenance.dism_service import DismService
from app.maintenance.sfc_service import SfcService
from app.maintenance.maintenance_runner import MaintenanceRunner
from app.maintenance.quick_runner import QuickMaintenanceRunner
from app.maintenance.browser_cleaner import BrowserCleaner, BROWSER_PROFILES
from app.utils.admin_check import is_admin
from app.utils.activity_log import ActivityLog


class _BrowserCleanWorker(QObject):
    progress = Signal(str)
    done = Signal(dict)

    def __init__(self, selected_browsers, clean_cache, clean_cookies, clean_history):
        super().__init__()
        self.selected_browsers = selected_browsers
        self.clean_cache = clean_cache
        self.clean_cookies = clean_cookies
        self.clean_history = clean_history

    def run(self):
        summary = {"success_count": 0, "total_freed_str": "0 B", "details": [], "running_errors": []}
        total_bytes = 0
        for bid in self.selected_browsers:
            bname = BROWSER_PROFILES.get(bid, {}).get("name", bid)
            self.progress.emit(f"Limpiando {bname}...")
            res = BrowserCleaner.clean_browser(
                bid, self.clean_cache, self.clean_cookies, self.clean_history
            )
            if res.get("process_running"):
                summary["running_errors"].append(res.get("error", ""))
            elif res.get("success"):
                summary["success_count"] += 1
                total_bytes += res.get("freed_bytes", 0)
                summary["details"].append(f"{bname}: {res.get('freed_str', '0 B')} liberados")
            else:
                summary["details"].append(f"{bname}: Error - {res.get('error', 'desconocido')}")

        from app.utils.helpers import format_bytes
        summary["total_freed_str"] = format_bytes(total_bytes)
        self.done.emit(summary)


class MaintenancePage(QWidget):
    """Preventive maintenance and system health management with Quick & Full profiles and Browser Cleaner."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.logger = ActivityLog()
        self.current_worker = None
        self._browser_thread = None
        self._browser_worker = None
        self.browser_checkboxes = {}

        self._setup_ui()

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 20)
        layout.setSpacing(20)

        # Header status
        header_row = QHBoxLayout()
        title_lbl = QLabel("Centro de Mantenimiento y Protección")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.badge_admin = StatusBadge("Verificando permisos...", "info")
        header_row.addWidget(title_lbl)
        header_row.addWidget(self.badge_admin)
        header_row.addStretch()
        layout.addLayout(header_row)

        # ---------------------------------------------------------------------
        # 1. PERFIL: MANTENIMIENTO RÁPIDO
        # ---------------------------------------------------------------------
        quick_card = Card()
        q_layout = QVBoxLayout()
        q_layout.setSpacing(10)

        q_title_row = QHBoxLayout()
        q_title = QLabel("⚡ Mantenimiento Rápido")
        q_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #22C55E;")
        q_badge = StatusBadge("~15-45 seg", "success")
        q_title_row.addWidget(q_title)
        q_title_row.addWidget(q_badge)
        q_title_row.addStretch()
        q_layout.addLayout(q_title_row)

        q_desc = QLabel(
            "Optimización ágil recomendada para uso periódico: crea automáticamente un punto de restauración "
            "('Jakso - Mantenimiento Rápido'), limpia archivos temporales (%TEMP%, Windows\\Temp, CrashDumps, "
            "INetCache, reportes de error WER y caché de miniaturas), sanea entradas huérfanas en el Registro "
            "(con respaldo .reg previo) y vacía la papelera de reciclaje de forma segura sin congelar el sistema. "
            "No toca navegadores ni ejecuta reparaciones pesadas de Windows (SFC/DISM)."
        )
        q_desc.setProperty("class", "card-subtitle")
        q_desc.setWordWrap(True)
        q_layout.addWidget(q_desc)

        q_options = QHBoxLayout()
        self.chk_empty_bin_quick = QCheckBox("Autorizar vaciado de papelera de reciclaje durante el proceso")
        self.chk_empty_bin_quick.setChecked(True)
        q_options.addWidget(self.chk_empty_bin_quick)
        q_options.addStretch()
        q_layout.addLayout(q_options)

        q_actions = QHBoxLayout()
        self.btn_run_quick = SuccessButton("⚡ Iniciar Mantenimiento Rápido")
        self.btn_run_quick.clicked.connect(self._start_quick_maintenance)
        self.btn_cancel_quick = DangerButton("Detener")
        self.btn_cancel_quick.setVisible(False)
        self.btn_cancel_quick.clicked.connect(self._cancel_quick_maintenance)
        q_actions.addWidget(self.btn_run_quick)
        q_actions.addWidget(self.btn_cancel_quick)
        q_actions.addStretch()
        q_layout.addLayout(q_actions)

        self.q_progress = QProgressBar()
        self.q_progress.setRange(0, 100)
        self.q_progress.setValue(0)
        self.q_progress.setVisible(False)
        q_layout.addWidget(self.q_progress)

        self.q_lbl_step = QLabel("")
        self.q_lbl_step.setProperty("class", "text-muted")
        self.q_lbl_step.setVisible(False)
        q_layout.addWidget(self.q_lbl_step)

        self.q_log = QTextEdit()
        self.q_log.setReadOnly(True)
        self.q_log.setMinimumHeight(100)
        self.q_log.setMaximumHeight(160)
        self.q_log.setVisible(False)
        q_layout.addWidget(self.q_log)

        quick_card.content_layout.addLayout(q_layout)
        layout.addWidget(quick_card)

        # ---------------------------------------------------------------------
        # 2. PERFIL: MANTENIMIENTO COMPLETO
        # ---------------------------------------------------------------------
        full_card = Card()
        f_layout = QVBoxLayout()
        f_layout.setSpacing(10)

        f_title_row = QHBoxLayout()
        f_title = QLabel("🛡️ Mantenimiento Preventivo Completo")
        f_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #A855F7;")
        f_badge = StatusBadge("15-40 min (Requiere Admin)", "info")
        f_title_row.addWidget(f_title)
        f_title_row.addWidget(f_badge)
        f_title_row.addStretch()
        f_layout.addLayout(f_title_row)

        f_desc = QLabel(
            "Secuencia integral profunda de auditoría y saneamiento: crea un punto de restauración seguro, "
            "ejecuta limpieza profunda de temporales y cachés residuales, análisis y reparación de la imagen "
            "de Windows con DISM (/ScanHealth y /RestoreHealth vía Windows Update) y comprobación exhaustiva "
            "de integridad de archivos del sistema protegidos mediante SFC (/scannow). Deja el sistema operativo "
            "completamente verificado y reparado."
        )
        f_desc.setProperty("class", "card-subtitle")
        f_desc.setWordWrap(True)
        f_layout.addWidget(f_desc)

        f_options = QHBoxLayout()
        self.chk_empty_bin = QCheckBox("Autorizar vaciado de papelera de reciclaje durante el proceso")
        self.chk_empty_bin.setChecked(False)
        f_options.addWidget(self.chk_empty_bin)
        f_options.addStretch()
        f_layout.addLayout(f_options)

        f_actions = QHBoxLayout()
        self.btn_run_full = PrimaryButton("🚀 Iniciar Mantenimiento Completo")
        self.btn_run_full.clicked.connect(self._start_full_maintenance)
        self.btn_cancel_full = DangerButton("Detener")
        self.btn_cancel_full.setVisible(False)
        self.btn_cancel_full.clicked.connect(self._cancel_full_maintenance)
        f_actions.addWidget(self.btn_run_full)
        f_actions.addWidget(self.btn_cancel_full)
        f_actions.addStretch()
        f_layout.addLayout(f_actions)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        f_layout.addWidget(self.progress_bar)

        self.lbl_step_status = QLabel("")
        self.lbl_step_status.setProperty("class", "text-muted")
        self.lbl_step_status.setVisible(False)
        f_layout.addWidget(self.lbl_step_status)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setMinimumHeight(140)
        self.txt_log.setVisible(False)
        f_layout.addWidget(self.txt_log)

        full_card.content_layout.addLayout(f_layout)
        layout.addWidget(full_card)

        # ---------------------------------------------------------------------
        # 3. MÓDULO: LIMPIEZA Y RESTABLECIMIENTO DE NAVEGADORES
        # ---------------------------------------------------------------------
        browser_card = Card()
        b_layout = QVBoxLayout()
        b_layout.setSpacing(12)

        b_title_row = QHBoxLayout()
        b_title = QLabel("🌐 Limpieza y Restablecimiento de Navegadores")
        b_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #38BDF8;")
        b_badge = StatusBadge("Chrome, Brave, Edge, Opera, Firefox", "info")
        b_title_row.addWidget(b_title)
        b_title_row.addWidget(b_badge)
        b_title_row.addStretch()
        b_layout.addLayout(b_title_row)

        b_desc = QLabel(
            "Detecta automáticamente los navegadores instalados en el sistema y permite purgar de forma "
            "segura cachés acumuladas, cookies/sesiones temporales corruptas e historial de navegación, "
            "solucionando problemas de carga lenta o páginas dañadas. Nunca elimina contraseñas guardadas "
            "ni extensiones sincronizadas."
        )
        b_desc.setProperty("class", "card-subtitle")
        b_desc.setWordWrap(True)
        b_layout.addWidget(b_desc)

        # Browser checkboxes
        self.browser_selection_layout = QHBoxLayout()
        self.browser_selection_layout.setSpacing(14)
        b_layout.addLayout(self.browser_selection_layout)

        # Cleaning scope options
        scope_box = QHBoxLayout()
        scope_box.setSpacing(16)
        self.chk_b_cache = QCheckBox("Limpiar Caché Web y Shaders")
        self.chk_b_cache.setChecked(True)
        self.chk_b_cookies = QCheckBox("Cookies y Sesiones Temporales")
        self.chk_b_cookies.setChecked(True)
        self.chk_b_history = QCheckBox("Historial de Navegación")
        self.chk_b_history.setChecked(False)
        scope_box.addWidget(self.chk_b_cache)
        scope_box.addWidget(self.chk_b_cookies)
        scope_box.addWidget(self.chk_b_history)
        scope_box.addStretch()
        b_layout.addLayout(scope_box)

        # Action row
        b_action_row = QHBoxLayout()
        self.btn_clean_browsers = PrimaryButton("🧹 Limpiar Navegadores Seleccionados")
        self.btn_clean_browsers.clicked.connect(self._on_clean_browsers_clicked)
        self.lbl_browser_status = QLabel("")
        self.lbl_browser_status.setProperty("class", "text-muted")
        b_action_row.addWidget(self.btn_clean_browsers)
        b_action_row.addWidget(self.lbl_browser_status)
        b_action_row.addStretch()
        b_layout.addLayout(b_action_row)

        browser_card.content_layout.addLayout(b_layout)
        layout.addWidget(browser_card)

        # ---------------------------------------------------------------------
        # 4. HERRAMIENTAS INDIVIDUALES
        # ---------------------------------------------------------------------
        layout.addWidget(SectionHeader("Herramientas Individuales", "Ejecuta operaciones específicas de forma independiente"))

        tools_grid = QGridLayout()
        tools_grid.setSpacing(14)

        card_rp = ActionCard(
            "💾 Crear Punto de Restauración",
            "Crea un punto seguro en Windows denominado 'Jakso - Mantenimiento Preventivo'"
        )
        card_rp.clicked.connect(self._on_create_restore_point)
        tools_grid.addWidget(card_rp, 0, 0)

        card_temp = ActionCard(
            "🧹 Limpieza de Temporales y Logs",
            "Elimina archivos temporales de usuario (%TEMP%), sistema y caché de red"
        )
        card_temp.clicked.connect(self._on_clean_temps)
        tools_grid.addWidget(card_temp, 0, 1)

        card_bin = ActionCard(
            "🗑️ Vaciar Papelera de Reciclaje",
            "Consulta el tamaño ocupado y vacía definitivamente el contenido"
        )
        card_bin.clicked.connect(self._on_empty_recycle_bin)
        tools_grid.addWidget(card_bin, 1, 0)

        card_reg = ActionCard(
            "🔍 Saneamiento Preventivo del Registro",
            "Inspecciona referencias huérfanas en HKCU con copia de seguridad previa"
        )
        card_reg.clicked.connect(self._on_registry_health)
        tools_grid.addWidget(card_reg, 1, 1)

        card_dism_scan = ActionCard(
            "🩺 Comprobar Imagen Windows (DISM)",
            "Ejecuta DISM /ScanHealth para comprobar si el almacén de componentes está dañado"
        )
        card_dism_scan.clicked.connect(self._on_dism_scan)
        tools_grid.addWidget(card_dism_scan, 2, 0)

        card_dism_restore = ActionCard(
            "🩹 Reparar Imagen Windows (DISM)",
            "Ejecuta DISM /RestoreHealth para reparar componentes dañados vía Windows Update"
        )
        card_dism_restore.clicked.connect(self._on_dism_restore)
        tools_grid.addWidget(card_dism_restore, 2, 1)

        card_sfc = ActionCard(
            "🛡️ Reparar Archivos de Sistema (SFC)",
            "Ejecuta sfc /scannow para reparar archivos protegidos de Windows dañados o ausentes"
        )
        card_sfc.clicked.connect(self._on_sfc_scan)
        tools_grid.addWidget(card_sfc, 3, 0, 1, 2)

        layout.addLayout(tools_grid)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def on_show(self):
        """Update admin badge and detect installed browsers."""
        has_admin = is_admin()
        if has_admin:
            self.badge_admin.set_status("Permisos de Administrador Activos", "success")
        else:
            self.badge_admin.set_status("Sin Permisos de Administrador", "warning")

        self._refresh_detected_browsers()

    def _refresh_detected_browsers(self):
        """Detect and display checkboxes for installed browsers."""
        # Clear existing
        while self.browser_selection_layout.count():
            item = self.browser_selection_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.browser_checkboxes.clear()

        installed = BrowserCleaner.detect_installed()
        if not installed:
            lbl = QLabel("No se detectaron perfiles de navegadores compatibles.")
            lbl.setProperty("class", "text-muted")
            self.browser_selection_layout.addWidget(lbl)
            self.btn_clean_browsers.setEnabled(False)
            return

        self.btn_clean_browsers.setEnabled(True)
        for bid, binfo in installed.items():
            chk = QCheckBox(f"{binfo.get('icon', '🌐')} {binfo.get('name', bid)}")
            chk.setChecked(True)
            self.browser_checkboxes[bid] = chk
            self.browser_selection_layout.addWidget(chk)
        self.browser_selection_layout.addStretch()

    # -------------------------------------------------------------------------
    # 1. QUICK MAINTENANCE HANDLERS
    # -------------------------------------------------------------------------
    def _start_quick_maintenance(self):
        self.btn_run_quick.setEnabled(False)
        self.btn_cancel_quick.setVisible(True)
        self.q_progress.setVisible(True)
        self.q_progress.setValue(0)
        self.q_lbl_step.setVisible(True)
        self.q_log.setVisible(True)
        self.q_log.clear()
        self.q_log.append("=== INICIANDO MANTENIMIENTO RÁPIDO ===")

        empty_bin_ok = self.chk_empty_bin_quick.isChecked()
        self.current_worker = QuickMaintenanceRunner(empty_bin_authorized=empty_bin_ok)
        self.current_worker.signals.progress.connect(self._on_quick_progress)
        self.current_worker.signals.step_completed.connect(self._on_quick_step)
        self.current_worker.signals.result.connect(self._on_quick_finished)
        self.current_worker.signals.cancelled.connect(self._on_quick_cancelled)
        self.current_worker.start()

    def _cancel_quick_maintenance(self):
        if self.current_worker:
            self.current_worker.cancel()
            self.q_lbl_step.setText("Cancelando...")

    def _on_quick_progress(self, percent: int, msg: str):
        self.q_progress.setValue(percent)
        self.q_lbl_step.setText(msg)

    def _on_quick_step(self, name: str, success: bool, detail: str):
        icon = "✓" if success else "✗"
        self.q_log.append(f"[{icon}] {name}: {detail}")

    def _on_quick_finished(self, report: dict):
        self.btn_run_quick.setEnabled(True)
        self.btn_cancel_quick.setVisible(False)
        self.q_log.append(f"\n✅ Completado en {report.get('total_duration_seconds', 0)} segundos.")
        all_ok = report.get("all_passed", False)
        status = "completado exitosamente sin errores." if all_ok else "completado con advertencias puntuales."
        QMessageBox.information(
            self,
            "Mantenimiento Rápido",
            f"El mantenimiento rápido ha {status}\nTiempo transcurrido: {report.get('total_duration_seconds', 0)} s."
        )

    def _on_quick_cancelled(self):
        self.btn_run_quick.setEnabled(True)
        self.btn_cancel_quick.setVisible(False)
        self.q_log.append("\n[!] Proceso cancelado por el usuario.")

    # -------------------------------------------------------------------------
    # 2. FULL MAINTENANCE HANDLERS
    # -------------------------------------------------------------------------
    def _start_full_maintenance(self):
        if not is_admin():
            reply = QMessageBox.question(
                self,
                "Permisos Recomendados",
                "Se recomienda ejecutar Jakso como Administrador para completar tareas como DISM y SFC.\n\n¿Deseas continuar de todos modos?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return

        self.btn_run_full.setEnabled(False)
        self.btn_cancel_full.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.lbl_step_status.setVisible(True)
        self.txt_log.setVisible(True)
        self.txt_log.clear()
        self.txt_log.append("=== INICIANDO MANTENIMIENTO PREVENTIVO COMPLETO ===")

        empty_bin_ok = self.chk_empty_bin.isChecked()
        self.current_worker = MaintenanceRunner(empty_bin_authorized=empty_bin_ok)
        self.current_worker.signals.progress.connect(self._on_full_progress)
        self.current_worker.signals.step_completed.connect(self._on_step_done)
        self.current_worker.signals.result.connect(self._on_full_finished)
        self.current_worker.signals.cancelled.connect(self._on_full_cancelled)
        self.current_worker.start()

    def _cancel_full_maintenance(self):
        if self.current_worker:
            self.current_worker.cancel()
            self.lbl_step_status.setText("Cancelando después del paso actual...")

    def _on_full_progress(self, percent: int, msg: str):
        self.progress_bar.setValue(percent)
        self.lbl_step_status.setText(msg)

    def _on_step_done(self, name: str, success: bool, detail: str):
        icon = "✓" if success else "✗"
        self.txt_log.append(f"[{icon}] {name}: {detail}")

    def _on_full_finished(self, report: dict):
        self.btn_run_full.setEnabled(True)
        self.btn_cancel_full.setVisible(False)
        self.txt_log.append("\n=== PROCESO FINALIZADO ===")
        self.txt_log.append(f"Tiempo total transcurrido: {report.get('total_duration_seconds', 0)} segundos.")

        all_ok = report.get("all_passed", False)
        status_text = "completado exitosamente sin errores." if all_ok else "completado con advertencias o errores puntuales."
        QMessageBox.information(
            self,
            "Mantenimiento Completo",
            f"El mantenimiento preventivo ha {status_text}\n\nConsulta el registro detallado en pantalla o en la sección Historial."
        )

    def _on_full_cancelled(self):
        self.btn_run_full.setEnabled(True)
        self.btn_cancel_full.setVisible(False)
        self.txt_log.append("\n[!] Proceso detenido por el usuario.")
        QMessageBox.warning(self, "Mantenimiento Cancelado", "El mantenimiento fue cancelado por el usuario.")

    # -------------------------------------------------------------------------
    # 3. BROWSER CLEANER HANDLER
    # -------------------------------------------------------------------------
    def _on_clean_browsers_clicked(self):
        selected = [bid for bid, chk in self.browser_checkboxes.items() if chk.isChecked()]
        if not selected:
            QMessageBox.information(self, "Sin Selección", "Por favor selecciona al menos un navegador para limpiar.")
            return

        clean_cache = self.chk_b_cache.isChecked()
        clean_cookies = self.chk_b_cookies.isChecked()
        clean_history = self.chk_b_history.isChecked()

        if not any([clean_cache, clean_cookies, clean_history]):
            QMessageBox.information(self, "Sin Elementos", "Selecciona al menos una categoría a limpiar (caché, cookies o historial).")
            return

        reply = QMessageBox.question(
            self,
            "Confirmar Limpieza de Navegadores",
            f"Se procederá a limpiar los navegadores seleccionados ({len(selected)}).\n\n"
            "Asegúrate de haber guardado tu trabajo y haber cerrado las ventanas de los navegadores seleccionados.\n\n"
            "¿Deseas continuar?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        self.btn_clean_browsers.setEnabled(False)
        self.lbl_browser_status.setText("Limpiando...")

        self._browser_thread = QThread()
        self._browser_worker = _BrowserCleanWorker(selected, clean_cache, clean_cookies, clean_history)
        self._browser_worker.moveToThread(self._browser_thread)
        self._browser_thread.started.connect(self._browser_worker.run)
        self._browser_worker.progress.connect(lambda msg: self.lbl_browser_status.setText(msg))
        self._browser_worker.done.connect(self._on_browser_clean_done)
        self._browser_worker.done.connect(self._browser_thread.quit)
        self._browser_thread.start()

    def _on_browser_clean_done(self, summary: dict):
        self.btn_clean_browsers.setEnabled(True)
        self.lbl_browser_status.setText("")

        running_errs = summary.get("running_errors", [])
        if running_errs:
            QMessageBox.warning(
                self,
                "Navegadores en Ejecución",
                "No se pudieron limpiar algunos navegadores porque continúan en ejecución:\n\n• " +
                "\n• ".join(running_errs) +
                "\n\nPor favor ciérralos completamente e intenta de nuevo."
            )

        details = summary.get("details", [])
        detail_msg = "\n".join(details) if details else "Sin operaciones registradas."
        freed = summary.get("total_freed_str", "0 B")
        self.logger.log("Limpieza de Navegadores", "OK", f"Liberados {freed}. {len(details)} navegadores.")
        QMessageBox.information(
            self,
            "Limpieza de Navegadores Finalizada",
            f"Operación finalizada:\n\n• Espacio liberado: {freed}\n\nDetalle:\n{detail_msg}"
        )

    # -------------------------------------------------------------------------
    # 4. INDIVIDUAL TOOL HANDLERS
    # -------------------------------------------------------------------------
    def _on_create_restore_point(self):
        if not is_admin():
            QMessageBox.warning(self, "Permiso Requerido", "Crear un punto de restauración requiere permisos de administrador.")
            return

        ok, msg = RestorePointManager.create_restore_point()
        self.logger.log("Punto de Restauración Individual", "OK" if ok else "ERROR", msg)
        if ok:
            QMessageBox.information(self, "Punto de Restauración", msg)
        else:
            QMessageBox.warning(self, "Punto de Restauración", msg)

    def _on_clean_temps(self):
        res = TempCleaner.clean_selected(["user_temp", "windows_temp", "local_app_temp", "inet_cache"])
        msg = f"Se han liberado {res['total_freed_str']} de espacio en disco.\nArchivos eliminados: {res['total_files_deleted']}\nArchivos en uso omitidos: {res['total_skipped']}"
        self.logger.log("Limpieza de Temporales Individual", "OK", msg)
        QMessageBox.information(self, "Limpieza de Temporales", msg)

    def _on_empty_recycle_bin(self):
        info = RecycleBinManager.get_info()
        items = info.get("item_count", 0)
        size = info.get("size_str", "0 B")

        if items == 0:
            QMessageBox.information(self, "Papelera de Reciclaje", "La papelera de reciclaje ya se encuentra vacía.")
            return

        reply = QMessageBox.question(
            self,
            "Confirmar Vaciado",
            f"La papelera de reciclaje contiene {items} elementos ({size}).\n\n¿Deseas eliminar definitivamente todos los elementos?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            ok, msg = RecycleBinManager.empty_bin()
            self.logger.log("Vaciado de Papelera Individual", "OK" if ok else "ERROR", msg)
            if ok:
                QMessageBox.information(self, "Papelera de Reciclaje", msg)
            else:
                QMessageBox.warning(self, "Papelera de Reciclaje", msg)

    def _on_registry_health(self):
        issues = RegistryHealth.scan()
        if not issues:
            QMessageBox.information(
                self,
                "Saneamiento del Registro",
                "El análisis preventivo no detectó entradas huérfanas en las áreas inspeccionadas de HKCU."
            )
            return

        count = len(issues)
        sample = "\n".join([f"• {i['category']}: {i['detail']}" for i in issues[:5]])
        if count > 5:
            sample += f"\n... y {count - 5} elementos más."

        reply = QMessageBox.question(
            self,
            "Saneamiento del Registro",
            f"Se encontraron {count} entradas huérfanas en el Registro.\n\n{sample}\n\n"
            "Se generará una copia de seguridad (.reg) antes de proceder.\n¿Deseas corregir estos elementos?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            fixed, errors, bpath = RegistryHealth.fix_issues(issues)
            self.logger.log("Saneamiento de Registro Individual", "OK", f"Corregidos: {fixed}. Backup en: {bpath}")
            QMessageBox.information(
                self,
                "Registro Saneado",
                f"Operación finalizada:\n\n• Elementos saneados: {fixed}\n• Errores: {errors}\n• Copia de seguridad guardada en:\n{bpath}"
            )

    def _launch_external_cmd(self, title: str, command: str, log_name: str):
        """Launch a system command in an external CMD window without blocking the UI."""
        import subprocess
        import ctypes

        # Log to activity history
        self.logger.log(
            operation=log_name,
            result="LANZADO",
            detail=f"Consola externa iniciada: {command}"
        )

        # Build CMD command: set title, run the command, then keep window open via /k
        cmd_args = f'/k "title {title} && {command}"'

        try:
            if is_admin():
                # Already elevated: just open a new console window
                subprocess.Popen(
                    f'cmd.exe {cmd_args}',
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                    shell=True,
                )
            else:
                # Request UAC elevation
                ret = ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", "cmd.exe",
                    cmd_args,
                    None, 1
                )
                if ret <= 32:
                    QMessageBox.warning(
                        self, "Elevación Cancelada",
                        f"No se pudo obtener permisos de Administrador para:\n{log_name}\n\n"
                        "Esta operación requiere privilegios elevados."
                    )
                    return
        except Exception as e:
            QMessageBox.warning(
                self, "Error al Lanzar Herramienta",
                f"No se pudo iniciar la consola externa:\n{e}"
            )

    def _on_dism_scan(self):
        self._launch_external_cmd(
            title="Jakso - Comprobar Imagen Windows (DISM)",
            command="DISM /Online /Cleanup-Image /ScanHealth",
            log_name="DISM ScanHealth Individual",
        )

    def _on_dism_restore(self):
        self._launch_external_cmd(
            title="Jakso - Reparar Imagen Windows (DISM)",
            command="DISM /Online /Cleanup-Image /RestoreHealth",
            log_name="DISM RestoreHealth Individual",
        )

    def _on_sfc_scan(self):
        self._launch_external_cmd(
            title="Jakso - Reparar Archivos de Sistema (SFC)",
            command="sfc /scannow",
            log_name="SFC scannow Individual",
        )
