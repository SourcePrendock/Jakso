"""
JAKSO - Windows Tools Page (Herramientas de Windows) — Refactored
Tabs:
1. Diagnóstico y Licenciamiento (Windows + Microsoft Office)
2. Optimización y Red (Diagnósticos de red + restablecimiento)
3. Diagnóstico de Batería (Salud, ciclos, capacidad mWh, desktop detection)
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
    QScrollArea, QFrame, QMessageBox, QComboBox, QTextEdit,
    QTabWidget, QApplication, QPushButton, QProgressBar
)
from PySide6.QtCore import Qt, QThread, QObject, Signal

from app.config.constants import Colors
from app.ui.widgets.base_widgets import (
    Card, ActionCard, PrimaryButton, DangerButton, SuccessButton,
    SectionHeader, StatusBadge, InfoRow
)
from app.licensing.license_detector import LicenseDetector
from app.licensing.office_detector import OfficeDetector
from app.hardware.battery_info import BatteryInfo
from app.network.dns_tools import flush_dns
from app.network.network_reset import NetworkReset
from app.network.connectivity import NetworkDiagnostics
from app.network.adapter_manager import AdapterManager
from app.utils.admin_check import is_admin
from app.utils.activity_log import ActivityLog


class _LicensingWorker(QObject):
    done = Signal(int, object, object)  # (generation, win_lic, office_lic)

    def __init__(self, generation: int):
        super().__init__()
        self.generation = generation

    def run(self):
        try:
            win_lic = LicenseDetector.detect()
        except Exception:
            win_lic = {}
        try:
            office_lic = OfficeDetector.detect()
        except Exception:
            office_lic = {}
        self.done.emit(self.generation, win_lic, office_lic)


class _NetworkDiagWorker(QObject):
    done = Signal(dict)

    def run(self):
        diag = NetworkDiagnostics.get_network_details()
        self.done.emit(diag)


class _BatteryWorker(QObject):
    done = Signal(dict)

    def run(self):
        data = BatteryInfo.get_battery_data()
        self.done.emit(data)


class WindowsToolsPage(QWidget):
    """Central tabbed hub for Licensing, Network Tools, and Battery Diagnostics."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.logger = ActivityLog()

        self._lic_loaded = False
        self._lic_generation = 0
        self._net_loaded = False
        self._bat_loaded = False

        self._lic_thread = None
        self._lic_worker = None
        self._net_thread = None
        self._net_worker = None
        self._bat_thread = None
        self._bat_worker = None

        self._setup_ui()

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()

        # Tab 1: Diagnóstico y Licenciamiento (Windows + Office)
        self.tab_license = self._create_license_tab()
        self.tabs.addTab(self.tab_license, "Diagnóstico y Licenciamiento")

        # Tab 2: Red y Conectividad
        self.tab_network = self._create_network_tab()
        self.tabs.addTab(self.tab_network, "Optimización y Red")

        # Tab 3: Diagnóstico de Batería
        self.tab_battery = self._create_battery_tab()
        self.tabs.addTab(self.tab_battery, "Diagnóstico de Batería")

        self.tabs.currentChanged.connect(self._on_tab_changed)
        root_layout.addWidget(self.tabs)

    # -------------------------------------------------------------------------
    # TAB 1: LICENSING (Windows + Office)
    # -------------------------------------------------------------------------
    def _create_license_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Diagnóstico de Licenciamiento de Windows y Office",
            "Identificación del canal de activación y estado de licenciamiento del sistema"
        ))

        # Windows Card
        card_win = Card("Licenciamiento de Windows")
        cw = card_win.content_layout

        self.row_lic_edition = InfoRow("Edición:")
        self.row_lic_version = InfoRow("Versión:")
        self.row_lic_build = InfoRow("Compilación (Build):")
        self.row_lic_status = InfoRow("Estado de Activación:")
        self.row_lic_channel = InfoRow("Canal de Licencia:")
        self.row_lic_desc = InfoRow("Descripción:")
        self.row_lic_expire = InfoRow("Expiración:")
        self.row_lic_key = InfoRow("Clave Parcial:")

        cw.addWidget(self.row_lic_edition)
        cw.addWidget(self.row_lic_version)
        cw.addWidget(self.row_lic_build)
        cw.addWidget(self.row_lic_status)
        cw.addWidget(self.row_lic_channel)
        cw.addWidget(self.row_lic_desc)
        cw.addWidget(self.row_lic_expire)
        cw.addWidget(self.row_lic_key)
        layout.addWidget(card_win)

        # Office Card
        card_off = Card("Licenciamiento de Microsoft Office")
        co = card_off.content_layout

        self.lbl_office_state = QLabel("Consultando instalación de Microsoft Office...")
        self.lbl_office_state.setProperty("class", "text-muted")
        co.addWidget(self.lbl_office_state)

        self.row_off_name = InfoRow("Producto:")
        self.row_off_status = InfoRow("Estado de Licencia:")
        self.row_off_channel = InfoRow("Canal:")
        self.row_off_desc = InfoRow("Descripción:")
        self.row_off_expire = InfoRow("Expiración:")
        self.row_off_key = InfoRow("Clave Parcial:")

        self.office_rows = [
            self.row_off_name, self.row_off_status, self.row_off_channel,
            self.row_off_desc, self.row_off_expire, self.row_off_key
        ]
        for r in self.office_rows:
            r.setVisible(False)
            co.addWidget(r)

        layout.addWidget(card_off)

        # Refresh action row
        btn_row = QHBoxLayout()
        self.btn_refresh_lic = PrimaryButton("Analizar")
        self.btn_refresh_lic.clicked.connect(self._refresh_licensing_async)
        self.lbl_lic_status = QLabel("Estado: Sin analizar — Presiona 'Analizar' para consultar las licencias de Windows y Office")
        self.lbl_lic_status.setProperty("class", "text-muted")
        btn_row.addWidget(self.btn_refresh_lic)
        btn_row.addWidget(self.lbl_lic_status)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()
        scroll.setWidget(container)
        return scroll

    def _refresh_licensing_async(self):
        if self._lic_thread is not None and self._lic_thread.isRunning():
            return
        self._lic_generation += 1
        gen = self._lic_generation
        self.btn_refresh_lic.setEnabled(False)
        self.btn_refresh_lic.setText("Analizando...")
        self.lbl_lic_status.setText("Consultando licencias en segundo plano...")
        thread = QThread(self)
        worker = _LicensingWorker(gen)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.done.connect(self._on_licensing_ready)
        worker.done.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        self._lic_thread = thread
        self._lic_worker = worker
        thread.start()

    def _on_licensing_ready(self, gen: int, win_lic: dict, off_lic: dict):
        self.btn_refresh_lic.setEnabled(True)
        self.btn_refresh_lic.setText("Analizar")
        if gen != self._lic_generation:
            return
        self._lic_loaded = True
        self.lbl_lic_status.setText("Análisis completado.")

        # Windows
        self.row_lic_edition.set_value(win_lic.get("edition", "—"))
        self.row_lic_version.set_value(win_lic.get("version", "—"))
        self.row_lic_build.set_value(win_lic.get("build", "—"))
        self.row_lic_status.set_value(win_lic.get("activation_status", "—"))
        self.row_lic_channel.set_value(win_lic.get("license_type", "—"))
        self.row_lic_desc.set_value(win_lic.get("product_description", "—"))
        self.row_lic_expire.set_value(win_lic.get("expiration_date", "—"))
        self.row_lic_key.set_value(win_lic.get("partial_key", "—"))

        # Office
        if off_lic.get("found"):
            self.lbl_office_state.setVisible(False)
            for r in self.office_rows:
                r.setVisible(True)
            self.row_off_name.set_value(off_lic.get("product_name", "Microsoft Office"))
            self.row_off_status.set_value(off_lic.get("activation_status", "Desconocido"))
            self.row_off_channel.set_value(off_lic.get("channel", "Desconocido"))
            self.row_off_desc.set_value(off_lic.get("description", "—"))
            self.row_off_expire.set_value(off_lic.get("expiration", "—"))
            self.row_off_key.set_value(off_lic.get("partial_key", "—"))
        else:
            self.lbl_office_state.setVisible(True)
            self.lbl_office_state.setText("No se detectó instalación de Microsoft Office en este equipo.")
            for r in self.office_rows:
                r.setVisible(False)

    # -------------------------------------------------------------------------
    # TAB 2: NETWORK
    # -------------------------------------------------------------------------
    def _create_network_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Solución de Problemas y Diagnóstico de Red",
            "Comprueba conectividad y restablece componentes de red de forma individual o total"
        ))

        # Diagnostics Card
        diag_card = Card("Estado Actual de Conectividad")
        d_layout = diag_card.content_layout

        self.row_net_ip = InfoRow("Dirección IPv4:")
        self.row_net_ipv6 = InfoRow("Dirección IPv6:")
        self.row_net_gw = InfoRow("Puerta de Enlace:")
        self.row_net_dns = InfoRow("Servidores DNS:")
        self.row_net_ping = InfoRow("Latencia a Internet (8.8.8.8):")
        self.row_net_res = InfoRow("Resolución DNS (google.com):")

        d_layout.addWidget(self.row_net_ip)
        d_layout.addWidget(self.row_net_ipv6)
        d_layout.addWidget(self.row_net_gw)
        d_layout.addWidget(self.row_net_dns)
        d_layout.addWidget(self.row_net_ping)
        d_layout.addWidget(self.row_net_res)

        btn_diag_row = QHBoxLayout()
        self.btn_refresh_net = PrimaryButton("Comprobar Conectividad")
        self.btn_refresh_net.clicked.connect(self._refresh_network_async)
        self.lbl_net_status = QLabel("")
        self.lbl_net_status.setProperty("class", "text-muted")
        btn_diag_row.addWidget(self.btn_refresh_net)
        btn_diag_row.addWidget(self.lbl_net_status)
        btn_diag_row.addStretch()
        d_layout.addLayout(btn_diag_row)

        layout.addWidget(diag_card)

        # Individual Actions Grid
        layout.addWidget(SectionHeader("Acciones Individuales de Reparación"))
        net_actions_grid = QGridLayout()
        net_actions_grid.setSpacing(12)

        card_dns = ActionCard("1. Limpiar Caché DNS", "ipconfig /flushdns — Vacía la memoria caché de resolución de nombres")
        card_dns.clicked.connect(self._on_flush_dns)

        card_winsock = ActionCard("2. Restablecer Winsock", "netsh winsock reset — Restaura el catálogo de protocolos Winsock")
        card_winsock.clicked.connect(self._on_reset_winsock)

        card_tcp = ActionCard("3. Restablecer TCP/IP", "netsh int ip reset — Reinicializa la pila del protocolo IP a valores predeterminados")
        card_tcp.clicked.connect(self._on_reset_tcpip)

        card_release = ActionCard("4. Liberar Dirección IP", "ipconfig /release — Libera la asignación DHCP de los adaptadores")
        card_release.clicked.connect(self._on_release_ip)

        card_renew = ActionCard("5. Renovar Dirección IP", "ipconfig /renew — Solicita una nueva dirección IP al router DHCP")
        card_renew.clicked.connect(self._on_renew_ip)

        net_actions_grid.addWidget(card_dns, 0, 0)
        net_actions_grid.addWidget(card_winsock, 0, 1)
        net_actions_grid.addWidget(card_tcp, 1, 0)
        net_actions_grid.addWidget(card_release, 1, 1)
        net_actions_grid.addWidget(card_renew, 2, 0, 1, 2)
        layout.addLayout(net_actions_grid)

        # Adapter restart section
        adapter_card = Card("6. Reiniciar Adaptador de Red Físico")
        ad_layout = adapter_card.content_layout
        ad_row = QHBoxLayout()
        self.combo_adapters = QComboBox()
        self.combo_adapters.setMinimumWidth(260)
        btn_restart_ad = PrimaryButton("Reiniciar Adaptador Seleccionado")
        btn_restart_ad.clicked.connect(self._on_restart_adapter)
        ad_row.addWidget(self.combo_adapters)
        ad_row.addWidget(btn_restart_ad)
        ad_row.addStretch()
        ad_layout.addLayout(ad_row)
        layout.addWidget(adapter_card)

        # Full Reset Section
        full_reset_card = Card("8. Restablecimiento Completo de Red")
        fr_layout = full_reset_card.content_layout
        fr_desc = QLabel(
            "Ejecuta la secuencia completa de restauración: vaciado de DNS, liberación/renovación de IP, "
            "reinicio de Winsock y restablecimiento completo de TCP/IP. Requiere reiniciar el equipo."
        )
        fr_desc.setProperty("class", "card-subtitle")
        fr_desc.setWordWrap(True)
        fr_layout.addWidget(fr_desc)

        fr_btn_row = QHBoxLayout()
        btn_full_stack = DangerButton("Ejecutar Secuencia de Restablecimiento")
        btn_full_stack.clicked.connect(self._on_full_network_reset)
        btn_native_reset = QPushButton("Abrir Restablecimiento de Red de Windows (Configuración)")
        btn_native_reset.clicked.connect(NetworkReset.launch_windows_native_network_reset)
        fr_btn_row.addWidget(btn_full_stack)
        fr_btn_row.addWidget(btn_native_reset)
        fr_btn_row.addStretch()
        fr_layout.addLayout(fr_btn_row)

        layout.addWidget(full_reset_card)

        scroll.setWidget(container)
        return scroll

    def _refresh_network_async(self):
        self.btn_refresh_net.setEnabled(False)
        self.lbl_net_status.setText("Comprobando conectividad...")
        self._net_thread = QThread()
        self._net_worker = _NetworkDiagWorker()
        self._net_worker.moveToThread(self._net_thread)
        self._net_thread.started.connect(self._net_worker.run)
        self._net_worker.done.connect(self._on_network_ready)
        self._net_worker.done.connect(self._net_thread.quit)
        self._net_thread.start()

    def _on_network_ready(self, diag: dict):
        self._net_loaded = True
        self.btn_refresh_net.setEnabled(True)
        self.lbl_net_status.setText("")

        self.row_net_ip.set_value(diag.get("ipv4", "—"))
        self.row_net_ipv6.set_value(diag.get("ipv6", "—"))
        self.row_net_gw.set_value(diag.get("gateway", "—"))
        dns_str = ", ".join(diag.get("dns_servers", [])) or "No Disponible"
        self.row_net_dns.set_value(dns_str)
        self.row_net_ping.set_value(f"{diag.get('latency', '—')} (Internet {'OK' if diag.get('internet_access') else 'Sin Acceso'})")
        res_ok = diag.get("dns_resolution_ok", False)
        self.row_net_res.set_value("Correcta" if res_ok else "Fallo de resolución")

        # Update combo adapters
        self.combo_adapters.clear()
        try:
            adapters = AdapterManager.get_physical_adapters()
            for a in adapters:
                self.combo_adapters.addItem(f"{a['name']} ({a['type']} - {a['status']})", a['name'])
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # TAB 3: BATTERY DIAGNOSTICS
    # -------------------------------------------------------------------------
    def _create_battery_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader(
            "Diagnóstico y Salud de Batería",
            "Análisis del estado energético, desgaste de celdas, ciclos de recarga y capacidades de diseño"
        ))

        # Battery Health Card
        self.card_bat = Card("Estado General de la Batería")
        cb = self.card_bat.content_layout

        self.lbl_bat_message = QLabel("Consultando sensores de batería...")
        self.lbl_bat_message.setProperty("class", "card-subtitle")
        cb.addWidget(self.lbl_bat_message)

        # Health progress bar
        self.bar_health = QProgressBar()
        self.bar_health.setRange(0, 100)
        self.bar_health.setValue(0)
        self.bar_health.setTextVisible(True)
        self.bar_health.setFormat("Vida Útil: %p%")
        self.bar_health.setVisible(False)
        cb.addWidget(self.bar_health)

        self.row_bat_health = InfoRow("Salud Estimada:")
        self.row_bat_status = InfoRow("Estado de Carga:")
        self.row_bat_level = InfoRow("Nivel Actual:")
        self.row_bat_cycles = InfoRow("Ciclos de Carga:")
        self.row_bat_design_cap = InfoRow("Capacidad de Diseño:")
        self.row_bat_full_cap = InfoRow("Capacidad Total Actual:")
        self.row_bat_chem = InfoRow("Química de Celdas:")
        self.row_bat_volt = InfoRow("Voltaje:")

        self.bat_rows = [
            self.row_bat_health, self.row_bat_status, self.row_bat_level,
            self.row_bat_cycles, self.row_bat_design_cap, self.row_bat_full_cap,
            self.row_bat_chem, self.row_bat_volt
        ]
        for r in self.bat_rows:
            r.setVisible(False)
            cb.addWidget(r)

        layout.addWidget(self.card_bat)

        # Battery refresh button
        btn_row = QHBoxLayout()
        self.btn_refresh_bat = PrimaryButton("Actualizar Diagnóstico de Batería")
        self.btn_refresh_bat.clicked.connect(self._refresh_battery_async)
        self.lbl_bat_status = QLabel("")
        self.lbl_bat_status.setProperty("class", "text-muted")
        btn_row.addWidget(self.btn_refresh_bat)
        btn_row.addWidget(self.lbl_bat_status)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()
        scroll.setWidget(container)
        return scroll

    def _refresh_battery_async(self):
        self.btn_refresh_bat.setEnabled(False)
        self.lbl_bat_status.setText("Leyendo telemetría de batería...")
        self._bat_thread = QThread()
        self._bat_worker = _BatteryWorker()
        self._bat_worker.moveToThread(self._bat_thread)
        self._bat_thread.started.connect(self._bat_worker.run)
        self._bat_worker.done.connect(self._on_battery_ready)
        self._bat_worker.done.connect(self._bat_thread.quit)
        self._bat_thread.start()

    def _on_battery_ready(self, data: dict):
        self._bat_loaded = True
        self.btn_refresh_bat.setEnabled(True)
        self.lbl_bat_status.setText("")

        if not data.get("has_battery", False):
            self.lbl_bat_message.setText(
                "🖥️ Equipo de escritorio detectado: No se encontró ninguna batería instalada en el sistema."
            )
            self.bar_health.setVisible(False)
            for r in self.bat_rows:
                r.setVisible(False)
            return

        self.lbl_bat_message.setText(f"Dispositivo: {data.get('name', 'Batería principal')}")
        self.bar_health.setVisible(True)
        for r in self.bat_rows:
            r.setVisible(True)

        health_pct = data.get("health_percent")
        if health_pct is not None:
            self.bar_health.setValue(int(health_pct))
            self.row_bat_health.set_value(f"{health_pct}% ({data.get('health_label', '—')})")
        else:
            self.bar_health.setValue(0)
            self.row_bat_health.set_value("No calculable")

        self.row_bat_status.set_value(data.get("status", "—"))
        self.row_bat_level.set_value(f"{data.get('charge_percent', 0)}%")
        
        cycles = data.get("cycle_count")
        self.row_bat_cycles.set_value(str(cycles) if cycles is not None else "No reportado por firmware")

        d_cap = data.get("design_capacity_mwh", 0)
        f_cap = data.get("full_capacity_mwh", 0)
        self.row_bat_design_cap.set_value(f"{d_cap} mWh" if d_cap else "No disponible")
        self.row_bat_full_cap.set_value(f"{f_cap} mWh" if f_cap else "No disponible")
        self.row_bat_chem.set_value(data.get("chemistry", "—"))
        v_mv = data.get("voltage_mv", 0)
        self.row_bat_volt.set_value(f"{round(v_mv / 1000, 2)} V" if v_mv else "No disponible")

    # -------------------------------------------------------------------------
    # TAB CHANGE & ON SHOW
    # -------------------------------------------------------------------------
    def on_show(self):
        """Called on lazy show. Loads data for currently active tab."""
        idx = self.tabs.currentIndex()
        self._load_tab_data(idx)

    def _on_tab_changed(self, idx: int):
        self._load_tab_data(idx)

    def on_hide(self):
        """Invalidate pending licensing UI updates when leaving Herramientas."""
        self._lic_generation += 1
        if hasattr(self, "btn_refresh_lic"):
            self.btn_refresh_lic.setEnabled(True)
            self.btn_refresh_lic.setText("Analizar")

    def _load_tab_data(self, idx: int):
        # Tab 0 (Licenciamiento) no se analiza automáticamente; requiere clic en "Analizar".
        if idx == 1 and not self._net_loaded:
            self._refresh_network_async()
        elif idx == 2 and not self._bat_loaded:
            self._refresh_battery_async()

    # -------------------------------------------------------------------------
    # INDIVIDUAL NETWORK ACTION HANDLERS
    # -------------------------------------------------------------------------
    def _on_flush_dns(self):
        ok, msg = flush_dns()
        self.logger.log("Limpieza DNS", "OK" if ok else "ERROR", msg)
        QMessageBox.information(self, "Caché DNS", msg)

    def _on_reset_winsock(self):
        if not is_admin():
            QMessageBox.warning(self, "Permiso Requerido", "Restablecer Winsock requiere permisos de administrador.")
            return
        ok, msg, restart = NetworkReset.reset_winsock()
        self.logger.log("Winsock Reset", "OK" if ok else "ERROR", msg)
        info_extra = "\n\nSe requiere reiniciar Windows para completar la operación." if restart else ""
        QMessageBox.information(self, "Winsock Reset", f"{msg}{info_extra}")

    def _on_reset_tcpip(self):
        if not is_admin():
            QMessageBox.warning(self, "Permiso Requerido", "Restablecer TCP/IP requiere permisos de administrador.")
            return
        ok, msg, restart = NetworkReset.reset_tcpip()
        self.logger.log("TCP/IP Reset", "OK" if ok else "ERROR", msg)
        info_extra = "\n\nSe requiere reiniciar Windows para completar la operación." if restart else ""
        QMessageBox.information(self, "TCP/IP Reset", f"{msg}{info_extra}")

    def _on_release_ip(self):
        ok, msg, _ = NetworkReset.release_ip()
        self.logger.log("Release IP", "OK" if ok else "ERROR", msg)
        QMessageBox.information(self, "Liberar IP", msg)

    def _on_renew_ip(self):
        ok, msg, _ = NetworkReset.renew_ip()
        self.logger.log("Renew IP", "OK" if ok else "ERROR", msg)
        QMessageBox.information(self, "Renovar IP", msg)

    def _on_restart_adapter(self):
        ad_name = self.combo_adapters.currentData()
        if not ad_name:
            QMessageBox.warning(self, "Adaptador no seleccionado", "Por favor selecciona un adaptador válido.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar Reinicio de Adaptador",
            f"Se interrumpirá temporalmente la conexión en '{ad_name}'.\n\n¿Deseas continuar?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            ok, msg = AdapterManager.restart_adapter(ad_name)
            self.logger.log(f"Reinicio Adaptador {ad_name}", "OK" if ok else "ERROR", msg)
            QMessageBox.information(self, "Reinicio de Adaptador", msg)

    def _on_full_network_reset(self):
        if not is_admin():
            QMessageBox.warning(self, "Permiso Requerido", "El restablecimiento completo de red requiere permisos de administrador.")
            return

        reply = QMessageBox.question(
            self,
            "Advertencia de Interrupción de Red",
            "Esta operación interrumpirá temporalmente toda la conectividad a Internet y restablecerá los componentes de red a su estado inicial.\n\n"
            "Se requerirá reiniciar el equipo al finalizar.\n\n¿Deseas proceder?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            res = NetworkReset.execute_complete_stack_reset()
            self.logger.log("Restablecimiento Completo de Red", "OK" if res["success"] else "ERROR", "Secuencia de red ejecutada")
            msg = "Secuencia de restablecimiento ejecutada correctamente.\n\nPor favor reinicia Windows para que los cambios surtan efecto completo."
            QMessageBox.information(self, "Restablecimiento de Red", msg)
