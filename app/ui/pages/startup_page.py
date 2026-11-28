"""
JAKSO - Startup Programs Manager Page
Features:
1. Startup applications management table with refined aesthetics and high contrast states.
2. Fast Startup (Hiberboot) control card with full cold shutdown explanation.
3. RAM Optimization module (SysMain + Prefetcher disable).
"""

import subprocess
import winreg
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton, QMessageBox, QScrollArea, QFrame
)
from PySide6.QtCore import Qt, QThread, QObject, Signal
from PySide6.QtGui import QColor, QFont

from app.config.constants import Colors
from app.ui.widgets.base_widgets import (
    Card, PrimaryButton, DangerButton, SuccessButton, SectionHeader, StatusBadge
)
from app.utils.activity_log import ActivityLog
from app.utils.admin_check import is_admin


class _StartupWorker(QObject):
    done = Signal(object)

    def run(self):
        from app.core.startup_manager import StartupManager
        self.done.emit(StartupManager.get_startup_items())


class StartupPage(QWidget):
    """Startup programs management table + Fast Startup & RAM optimization."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.logger = ActivityLog()
        self.items_cache = []
        self._loaded = False
        self._thread = None
        self._worker = None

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
        layout.setSpacing(16)

        # 1. Header (clean, concise text that won't clip)
        layout.addWidget(SectionHeader(
            "Aplicaciones de Inicio de Windows",
            "Gestiona los programas que arrancan con el sistema. Reducir aplicaciones residentes "
            "agiliza el encendido y libera CPU y memoria RAM."
        ))

        # 2. Controls bar
        controls_card = Card()
        c_layout = QHBoxLayout()
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.setSpacing(12)

        self.btn_toggle = PrimaryButton("⟳ Habilitar / Deshabilitar")
        self.btn_toggle.clicked.connect(self._on_toggle_selected)

        btn_refresh = QPushButton("Actualizar Lista")
        btn_refresh.clicked.connect(self.refresh_items)

        self.lbl_loading = QLabel("Cargando lista de inicio...")
        self.lbl_loading.setProperty("class", "text-muted")
        self.lbl_loading.setVisible(False)

        c_layout.addWidget(self.btn_toggle)
        c_layout.addWidget(btn_refresh)
        c_layout.addWidget(self.lbl_loading)
        c_layout.addStretch()

        controls_card.content_layout.addLayout(c_layout)
        layout.addWidget(controls_card)

        # 3. Refined Startup Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Aplicación", "Origen", "Estado", "Comando / Ruta"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setShowGrid(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        self.table.setColumnWidth(2, 120)
        header.setSectionResizeMode(3, QHeaderView.Stretch)

        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table)

        self.lbl_info = QLabel("Total: 0 aplicaciones de inicio encontradas")
        self.lbl_info.setProperty("class", "text-muted")
        layout.addWidget(self.lbl_info)

        # 4. Fast Startup & RAM Optimization Card
        opt_card = Card("⚡ Inicio Rápido y Optimización de Memoria RAM")
        opt_layout = QVBoxLayout()
        opt_layout.setSpacing(14)

        # Fast Startup Sub-section
        fs_title = QLabel("Control de Inicio Rápido de Windows (Hiberboot)")
        fs_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        opt_layout.addWidget(fs_title)

        fs_status_row = QHBoxLayout()
        fs_status_lbl = QLabel("Estado actual del núcleo:")
        fs_status_lbl.setProperty("class", "card-subtitle")
        self.badge_fastboot = StatusBadge("CONSULTANDO...", "info")
        fs_status_row.addWidget(fs_status_lbl)
        fs_status_row.addWidget(self.badge_fastboot)
        fs_status_row.addStretch()
        opt_layout.addLayout(fs_status_row)

        fs_desc = QLabel(
            "Cuando Inicio Rápido está activo, Windows nunca realiza un apagado completo real: guarda "
            "una imagen del núcleo y los controladores en disco en un estado híbrido de suspensión/hibernación. "
            "Esto suele causar problemas de arranque, bloqueos de controladores y errores al aplicar actualizaciones. "
            "Desactivarlo obliga a Windows a realizar un apagado completo y limpio en cada sesión."
        )
        fs_desc.setWordWrap(True)
        fs_desc.setProperty("class", "text-muted")
        opt_layout.addWidget(fs_desc)

        fs_actions = QHBoxLayout()
        self.btn_disable_fastboot = DangerButton("⚡ Desactivar Inicio Rápido")
        self.btn_disable_fastboot.clicked.connect(self._on_disable_fastboot_clicked)
        self.btn_enable_fastboot = PrimaryButton("Activar Inicio Rápido")
        self.btn_enable_fastboot.clicked.connect(self._on_enable_fastboot_clicked)
        fs_actions.addWidget(self.btn_disable_fastboot)
        fs_actions.addWidget(self.btn_enable_fastboot)
        fs_actions.addStretch()
        opt_layout.addLayout(fs_actions)

        sep_line = QFrame()
        sep_line.setFrameShape(QFrame.HLine)
        sep_line.setStyleSheet("background-color: rgba(53, 53, 90, 0.4); max-height: 1px;")
        opt_layout.addWidget(sep_line)

        # RAM Optimization Sub-section
        ram_title = QLabel("Optimización de Memoria RAM (SysMain & Prefetcher)")
        ram_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        opt_layout.addWidget(ram_title)

        ram_desc = QLabel(
            "Deshabilita el servicio SysMain (SuperFetch) y el Prefetcher de Windows en el Registro. "
            "Elimina la precarga innecesaria de archivos en la memoria RAM y suprime lecturas redundantes "
            "en disco, ideal para unidades SSD y equipos donde se requiere máxima memoria disponible."
        )
        ram_desc.setWordWrap(True)
        ram_desc.setProperty("class", "text-muted")
        opt_layout.addWidget(ram_desc)

        ram_actions = QHBoxLayout()
        self.btn_optimize_ram = SuccessButton("🚀 Mejorar RAM (Deshabilitar SysMain / Prefetch)")
        self.btn_optimize_ram.clicked.connect(self._on_optimize_ram_clicked)
        ram_actions.addWidget(self.btn_optimize_ram)
        ram_actions.addStretch()
        opt_layout.addLayout(ram_actions)

        opt_card.content_layout.addLayout(opt_layout)
        layout.addWidget(opt_card)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def on_show(self):
        if not self._loaded:
            self.refresh_items()
        self._refresh_fastboot_status()

    # -------------------------------------------------------------------------
    # STARTUP ITEMS LIST
    # -------------------------------------------------------------------------
    def refresh_items(self):
        """Load startup items in background thread."""
        self.lbl_loading.setVisible(True)
        self.btn_toggle.setEnabled(False)
        self._thread = QThread()
        self._worker = _StartupWorker()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.done.connect(self._on_items_ready)
        self._worker.done.connect(self._thread.quit)
        self._thread.start()

    def _on_items_ready(self, items: list):
        self._loaded = True
        self.items_cache = items
        self.lbl_loading.setVisible(False)
        self.btn_toggle.setEnabled(True)

        bold_font = QFont()
        bold_font.setBold(True)

        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            item_name = QTableWidgetItem(item["name"])
            item_name.setFont(bold_font)
            item_name.setTextAlignment(int(Qt.AlignLeft | Qt.AlignVCenter))

            item_source = QTableWidgetItem(item["source"])
            item_source.setTextAlignment(int(Qt.AlignLeft | Qt.AlignVCenter))

            status_text = "Habilitado" if item["enabled"] else "Deshabilitado"
            item_status = QTableWidgetItem(f" {status_text} ")
            item_status.setTextAlignment(int(Qt.AlignCenter))
            item_status.setFont(bold_font)
            if item["enabled"]:
                item_status.setForeground(QColor("#22C55E"))
            else:
                item_status.setForeground(QColor("#6B6B85"))

            item_cmd = QTableWidgetItem(item["command"])
            item_cmd.setToolTip(item["command"])
            item_cmd.setTextAlignment(int(Qt.AlignLeft | Qt.AlignVCenter))

            self.table.setItem(row, 0, item_name)
            self.table.setItem(row, 1, item_source)
            self.table.setItem(row, 2, item_status)
            self.table.setItem(row, 3, item_cmd)

        self.lbl_info.setText(f"Total: {len(items)} aplicaciones configuradas para inicio.")

    def _on_toggle_selected(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.items_cache):
            QMessageBox.information(self, "Seleccionar Aplicación", "Por favor selecciona un programa de la tabla.")
            return

        item = self.items_cache[row]
        current_state = item["enabled"]
        target_state = not current_state
        action_name = "deshabilitar" if current_state else "habilitar"

        reply = QMessageBox.question(
            self, "Confirmar Cambio",
            f"¿Deseas {action_name} el inicio automático de '{item['name']}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            from app.core.startup_manager import StartupManager
            ok, msg = StartupManager.toggle_item(item, target_state)
            self.logger.log(
                f"Modificar Inicio ({item['name']})",
                "OK" if ok else "ERROR",
                f"Nuevo estado: {'Habilitado' if target_state else 'Deshabilitado'} - {msg}"
            )
            if ok:
                self._loaded = False
                self.refresh_items()
                QMessageBox.information(self, "Inicio de Windows", msg)
            else:
                QMessageBox.warning(self, "Error al Modificar", msg)

    # -------------------------------------------------------------------------
    # FAST STARTUP (HIBERBOOT)
    # -------------------------------------------------------------------------
    def _get_fastboot_status(self) -> str:
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Control\Session Manager\Power",
                0,
                winreg.KEY_READ
            ) as key:
                val, _ = winreg.QueryValueEx(key, "HiberbootEnabled")
                return "ACTIVADO" if val == 1 else "DESACTIVADO"
        except Exception:
            return "DESCONOCIDO"

    def _refresh_fastboot_status(self):
        status = self._get_fastboot_status()
        if status == "ACTIVADO":
            self.badge_fastboot.set_status("ACTIVADO (Apagado Híbrido)", "warning")
            self.btn_disable_fastboot.setEnabled(True)
            self.btn_enable_fastboot.setEnabled(False)
        elif status == "DESACTIVADO":
            self.badge_fastboot.set_status("DESACTIVADO (Apagado Completo)", "success")
            self.btn_disable_fastboot.setEnabled(False)
            self.btn_enable_fastboot.setEnabled(True)
        else:
            self.badge_fastboot.set_status("DESCONOCIDO", "error")

    def _on_disable_fastboot_clicked(self):
        if not is_admin():
            QMessageBox.warning(
                self,
                "Permisos Requeridos",
                "Modificar la configuración de Inicio Rápido requiere ejecutar Jakso como Administrador."
            )
            return

        reply = QMessageBox.question(
            self,
            "Confirmar Desactivación de Inicio Rápido",
            "¿Deseas desactivar el Inicio Rápido de Windows?\n\n"
            "Esto garantizará que el equipo realice un apagado en frío completo en cada ocasión, "
            "solucionando problemas con controladores y actualizaciones.\n\n"
            "¿Continuar?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        # Execute silently in background
        cmd = "Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Power' -Name 'HiberbootEnabled' -Value 0 -Type DWord -ErrorAction SilentlyContinue"
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            # winreg direct fallback
            try:
                with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SYSTEM\CurrentControlSet\Control\Session Manager\Power",
                    0,
                    winreg.KEY_SET_VALUE
                ) as key:
                    winreg.SetValueEx(key, "HiberbootEnabled", 0, winreg.REG_DWORD, 0)
            except Exception:
                pass

            self.logger.log("Desactivar Inicio Rápido", "OK", "HiberbootEnabled establecido en 0")
            self._refresh_fastboot_status()

            QMessageBox.information(
                self,
                "Inicio Rápido Desactivado",
                "Inicio Rápido está desactivado exitosamente.\n\n"
                "Explicación técnica:\n"
                "• Con Inicio Rápido activo, el equipo nunca realiza un apagado completo real: queda en un estado "
                "similar a suspensión/hibernación del núcleo, lo que suele causar inestabilidad de controladores, "
                "problemas de arranque dual y fallos al instalar actualizaciones de Windows.\n\n"
                "• Al estar desactivado, se asegura un apagado limpio, tradicional y completo de todos los componentes.\n\n"
                "Se recomienda reiniciar el equipo para que el cambio entre en vigor en el próximo apagado."
            )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo modificar la configuración: {e}")

    def _on_enable_fastboot_clicked(self):
        if not is_admin():
            QMessageBox.warning(self, "Permisos Requeridos", "Requiere permisos de administrador.")
            return

        cmd = "Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Power' -Name 'HiberbootEnabled' -Value 1 -Type DWord -ErrorAction SilentlyContinue"
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            try:
                with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SYSTEM\CurrentControlSet\Control\Session Manager\Power",
                    0,
                    winreg.KEY_SET_VALUE
                ) as key:
                    winreg.SetValueEx(key, "HiberbootEnabled", 0, winreg.REG_DWORD, 1)
            except Exception:
                pass

            self.logger.log("Activar Inicio Rápido", "OK", "HiberbootEnabled establecido en 1")
            self._refresh_fastboot_status()
            QMessageBox.information(self, "Inicio Rápido", "Inicio Rápido ha sido activado.")
        except Exception as e:
            QMessageBox.warning(self, "Error", str(e))

    # -------------------------------------------------------------------------
    # OPTIMIZE RAM (SysMain & Prefetch)
    # -------------------------------------------------------------------------
    def _on_optimize_ram_clicked(self):
        if not is_admin():
            QMessageBox.warning(
                self,
                "Permisos Requeridos",
                "Optimizar los servicios de memoria de Windows requiere ejecutar Jakso como Administrador."
            )
            return

        reply = QMessageBox.question(
            self,
            "Confirmar Optimización de Memoria RAM",
            "Esta operación realizará los siguientes ajustes en segundo plano:\n\n"
            "1. Desactivar Prefetcher de Windows (EnablePrefetcher = 0).\n"
            "2. Deshabilitar el servicio SysMain / SuperFetch (Start = 4).\n"
            "3. Detener inmediatamente el servicio SysMain.\n\n"
            "¿Deseas aplicar esta optimización?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        ps_script = """
Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters' -Name 'EnablePrefetcher' -Value 0 -Type DWord -ErrorAction SilentlyContinue
Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Services\\SysMain' -Name 'Start' -Value 4 -Type DWord -ErrorAction SilentlyContinue
Stop-Service -Name SysMain -Force -ErrorAction SilentlyContinue
"""
        try:
            # 1. Run PowerShell silently
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            # 2. Winreg fallback
            try:
                with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters",
                    0, winreg.KEY_SET_VALUE
                ) as k1:
                    winreg.SetValueEx(k1, "EnablePrefetcher", 0, winreg.REG_DWORD, 0)
            except Exception:
                pass

            try:
                with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SYSTEM\CurrentControlSet\Services\SysMain",
                    0, winreg.KEY_SET_VALUE
                ) as k2:
                    winreg.SetValueEx(k2, "Start", 0, winreg.REG_DWORD, 4)
            except Exception:
                pass

            # 3. Stop service via sc / net stop fallback
            subprocess.run(["sc", "stop", "SysMain"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)

            self.logger.log(
                "Mejorar RAM (SysMain / Prefetch)",
                "OK",
                "EnablePrefetcher=0, SysMain Start=4, Servicio SysMain detenido"
            )

            QMessageBox.information(
                self,
                "Optimización de RAM Aplicada",
                "Optimización de memoria aplicada exitosamente:\n\n"
                "• Prefetcher desactivado (EnablePrefetcher = 0)\n"
                "• Servicio SysMain (SuperFetch) deshabilitado (Start = 4)\n"
                "• Servicio SysMain detenido en tiempo de ejecución\n\n"
                "Esta configuración reduce el uso innecesario de RAM y suprime lecturas repetitivas en disco "
                "(recomendado para unidades SSD y equipos con alta demanda de memoria)."
            )
        except Exception as e:
            QMessageBox.warning(self, "Error en Optimización", f"Ocurrió un error al aplicar los cambios: {e}")
