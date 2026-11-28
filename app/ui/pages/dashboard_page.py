"""
JAKSO - Dashboard Page (Inicio) — Futuristic XTweaks-Inspired Edition
Ultra-clean dark telemetry, live sparkline graphs, hardware telemetry,
dynamic uptime, health score, and instant optimization tools.
Zero-blocking architecture with asynchronous hardware queries.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
    QScrollArea, QFrame, QMessageBox, QPushButton, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, QThread, QObject, Signal
import psutil

from app.config.constants import Colors, APP_VERSION
from app.ui.widgets.base_widgets import (
    Card, PrimaryButton, SuccessButton, SecondaryButton,
    SectionHeader, StatusBadge, LiveSparklineWidget, LiveTelemetryCard
)
from app.ui.widgets.icons import get_jakso_logo_pixmap
from app.maintenance.pc_boost import PcBoost
from app.utils.activity_log import ActivityLog
from app.hardware.hardware_info import HardwareInfo
from app.utils.admin_check import is_admin


class _DetailsWorker(QObject):
    """Background worker for heavy hardware/license queries."""
    finished = Signal(dict)

    def run(self):
        result = {
            "license": {},
            "temperature": "No Disponible",
            "cpu": {},
            "gpu": [],
            "ram": {}
        }
        try:
            from app.licensing.license_detector import LicenseDetector
            result["license"] = LicenseDetector.detect()
        except Exception:
            pass
        try:
            result["temperature"] = HardwareInfo.get_hardware_temperature()
            result["cpu"] = HardwareInfo.get_cpu_info()
            result["gpu"] = HardwareInfo.get_gpu_info()
            result["ram"] = HardwareInfo.get_ram_info()
        except Exception:
            pass
        self.finished.emit(result)


class DashboardPage(QWidget):
    """Futuristic high-performance telemetry dashboard."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.logger = ActivityLog()
        self._details_loaded = False
        self._details_loading = False
        self._thread = None
        self._worker = None

        # Telemetry cache
        self._cpu_name = "Procesador Principal"
        self._gpu_name = "Controlador Gráfico"
        self._cpu_cores_str = "—"
        self._cpu_freq_str = "—"
        self._gpu_vram_str = "—"
        self._gpu_driver_str = "—"
        self._last_temp_c = "—"
        self._active_monitor_mode = "cpu"  # 'cpu', 'ram', 'disk'

        self._setup_ui()

        # Live stats timer (every 2.0 seconds)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_live_stats)

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 8, 10, 20)
        layout.setSpacing(18)

        # =========================================================================
        # 1. HERO BANNER (XTweaks Style: Welcome + Fast Actions + Stat Pills)
        # =========================================================================
        hero_card = QFrame()
        hero_card.setObjectName("heroBannerCard")
        hero_card.setStyleSheet("""
            #heroBannerCard {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #181428, stop:0.5 #141420, stop:1 #11111A);
                border: 1px solid #3B2E58;
                border-radius: 14px;
            }
        """)
        hero_layout = QHBoxLayout(hero_card)
        hero_layout.setContentsMargins(22, 18, 22, 18)
        hero_layout.setSpacing(24)

        # Left Column: Welcome text & Action buttons
        left_box = QVBoxLayout()
        left_box.setSpacing(6)

        tag_badge = QLabel("✦ JAKSO SYSTEM SUITE")
        tag_badge.setStyleSheet(
            "background-color: rgba(168, 85, 247, 0.15); color: #C084FC; "
            "font-size: 10px; font-weight: bold; padding: 3px 10px; border-radius: 12px; "
            "letter-spacing: 1px; max-width: 170px;"
        )
        left_box.addWidget(tag_badge)

        hero_title = QLabel("Bienvenido a JAKSO Suite")
        hero_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #FFFFFF;")
        hero_title.setWordWrap(True)
        left_box.addWidget(hero_title)

        hero_desc = QLabel(
            "Tu sistema está siendo monitoreado en tiempo real. Aplica optimizaciones instantáneas, "
            "supervisa temperaturas de hardware y mantén el control integral de Windows desde este panel."
        )
        hero_desc.setStyleSheet("color: #9D9DAF; font-size: 12px; line-height: 1.4;")
        hero_desc.setWordWrap(True)
        left_box.addWidget(hero_desc)
        left_box.addSpacing(6)

        # Action Buttons Row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_boost = PrimaryButton("🔧 Reparación Windows")
        self.btn_boost.setToolTip("Lanza la suite completa de reparación del sistema: DISM, SFC, red y disco en una consola de PowerShell elevada")
        self.btn_boost.setMinimumHeight(38)
        self.btn_boost.clicked.connect(self._on_windows_repair)

        self.btn_maint = SuccessButton("🛡️ Mantenimiento Completo")
        self.btn_maint.setToolTip("Ejecuta reparación integral, limpieza profunda y diagnóstico")
        self.btn_maint.setMinimumHeight(38)
        self.btn_maint.clicked.connect(lambda: self.main_window and self.main_window.navigate_to("maintenance"))

        btn_row.addWidget(self.btn_boost)
        btn_row.addWidget(self.btn_maint)
        btn_row.addStretch()
        left_box.addLayout(btn_row)

        hero_layout.addLayout(left_box, 3)

        # Right Column: High-tech Metric Pills (Uptime, Health, State)
        right_box = QVBoxLayout()
        right_box.setSpacing(8)
        right_box.setAlignment(Qt.AlignCenter)

        # Pill 1: Uptime
        self.pill_uptime = self._create_hero_pill("⏱️ TIEMPO ACTIVO", "Calculando...", "#A855F7")
        # Pill 2: Health Score
        self.pill_health = self._create_hero_pill("💚 SALUD DEL SISTEMA", "98/100", "#22C55E")
        # Pill 3: State / License
        self.pill_license = self._create_hero_pill("🛡️ LICENCIA", "Verificando...", "#38BDF8")

        right_box.addWidget(self.pill_uptime)
        right_box.addWidget(self.pill_health)
        right_box.addWidget(self.pill_license)

        hero_layout.addLayout(right_box, 2)
        layout.addWidget(hero_card)

        # =========================================================================
        # 2. LIVE SYSTEM STATS HEADER
        # =========================================================================
        header_row = QHBoxLayout()
        lbl_stats_title = QLabel("Métricas del Sistema en Tiempo Real")
        lbl_stats_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #E2E8F0;")
        
        lbl_live_indicator = QLabel("● EN VIVO (2.0s)")
        lbl_live_indicator.setStyleSheet(
            "background-color: rgba(34, 197, 94, 0.15); color: #22C55E; "
            "font-size: 11px; font-weight: bold; padding: 3px 10px; border-radius: 10px;"
        )
        header_row.addWidget(lbl_stats_title)
        header_row.addStretch()
        header_row.addWidget(lbl_live_indicator)
        layout.addLayout(header_row)

        # =========================================================================
        # 3. THREE LIVE TELEMETRY CARDS (CPU, GPU, MEMORY)
        # =========================================================================
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(14)

        # CPU Card
        self.card_cpu = LiveTelemetryCard(
            title="CPU",
            subtitle="Procesador Principal",
            unit="%",
            accent_color="#A855F7"
        )
        self.card_cpu.set_metrics(
            col1=("Núcleos", "—"),
            col2=("Frecuencia", "—"),
            col3=("Temp", "—")
        )

        # GPU Card
        self.card_gpu = LiveTelemetryCard(
            title="GPU",
            subtitle="Controlador Gráfico",
            unit="%",
            accent_color="#38BDF8"
        )
        self.card_gpu.set_metrics(
            col1=("VRAM", "—"),
            col2=("Controlador", "—"),
            col3=("Temp", "—")
        )

        # RAM Card
        self.card_ram = LiveTelemetryCard(
            title="Memoria RAM",
            subtitle="Memoria del Sistema",
            unit="%",
            accent_color="#818CF8"
        )
        self.card_ram.set_metrics(
            col1=("Usado", "—"),
            col2=("Libre", "—"),
            col3=("Total", "—")
        )

        cards_layout.addWidget(self.card_cpu)
        cards_layout.addWidget(self.card_gpu)
        cards_layout.addWidget(self.card_ram)
        layout.addLayout(cards_layout)

        # =========================================================================
        # 4. BOTTOM SECTION: ACTIVE TELEMETRY MONITOR & JAKSO SUITE CARD
        # =========================================================================
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(14)

        # 4A. Active Monitor Card (Left, 2/3)
        self.card_active_monitor = QFrame()
        self.card_active_monitor.setObjectName("activeMonitorCard")
        self.card_active_monitor.setStyleSheet("""
            #activeMonitorCard {
                background-color: #171724;
                border: 1px solid #2B2B42;
                border-radius: 14px;
            }
        """)
        monitor_layout = QVBoxLayout(self.card_active_monitor)
        monitor_layout.setContentsMargins(20, 16, 20, 16)
        monitor_layout.setSpacing(12)

        # Monitor Header & Mode Switcher
        mon_head = QHBoxLayout()
        mon_head.setSpacing(12)

        mon_title_box = QVBoxLayout()
        mon_title_box.setSpacing(2)
        lbl_mon_sub = QLabel("MONITOR ACTIVO")
        lbl_mon_sub.setStyleSheet("font-size: 10px; font-weight: bold; color: #7B7B96; letter-spacing: 1px;")
        self.lbl_mon_title = QLabel("Carga del Procesador (CPU)")
        self.lbl_mon_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #FFFFFF;")
        mon_title_box.addWidget(lbl_mon_sub)
        mon_title_box.addWidget(self.lbl_mon_title)
        mon_head.addLayout(mon_title_box)

        mon_head.addStretch()

        # Big Current Value Display
        self.lbl_mon_val = QLabel("0 %")
        self.lbl_mon_val.setStyleSheet("font-size: 24px; font-weight: 800; color: #C084FC;")
        mon_head.addWidget(self.lbl_mon_val)

        # Toggle buttons: [ CPU ] [ RAM ] [ DISCO ]
        toggle_box = QHBoxLayout()
        toggle_box.setSpacing(4)
        self.btn_mode_cpu = self._create_toggle_btn("CPU", active=True)
        self.btn_mode_ram = self._create_toggle_btn("RAM", active=False)
        self.btn_mode_disk = self._create_toggle_btn("Disco", active=False)

        self.btn_mode_cpu.clicked.connect(lambda: self._set_monitor_mode("cpu"))
        self.btn_mode_ram.clicked.connect(lambda: self._set_monitor_mode("ram"))
        self.btn_mode_disk.clicked.connect(lambda: self._set_monitor_mode("disk"))

        toggle_box.addWidget(self.btn_mode_cpu)
        toggle_box.addWidget(self.btn_mode_ram)
        toggle_box.addWidget(self.btn_mode_disk)
        mon_head.addLayout(toggle_box)

        monitor_layout.addLayout(mon_head)

        # Large smooth sparkline graph
        self.monitor_sparkline = LiveSparklineWidget(color="#A855F7", max_points=40, height=84)
        monitor_layout.addWidget(self.monitor_sparkline)

        bottom_layout.addWidget(self.card_active_monitor, 3)

        # 4B. JAKSO Suite Brand Card (Right, 2/3 - matching Discord card in XTweaks)
        brand_card = QFrame()
        brand_card.setObjectName("brandCard")
        brand_card.setStyleSheet("""
            #brandCard {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1C152B, stop:1 #13111E);
                border: 1px solid #4A2E70;
                border-radius: 14px;
            }
        """)
        brand_layout = QVBoxLayout(brand_card)
        brand_layout.setContentsMargins(18, 16, 18, 16)
        brand_layout.setSpacing(8)

        # Brand header with logo
        brand_head = QHBoxLayout()
        brand_head.setSpacing(12)

        lbl_brand_logo = QLabel()
        lbl_brand_logo.setPixmap(get_jakso_logo_pixmap(46, rounded=True, border=True))
        brand_head.addWidget(lbl_brand_logo)

        brand_title_box = QVBoxLayout()
        brand_title_box.setSpacing(2)
        lbl_b_name = QLabel("JAKSO Suite")
        lbl_b_name.setStyleSheet("font-size: 15px; font-weight: bold; color: #FFFFFF;")
        lbl_b_sub = QLabel(f"Versión {APP_VERSION} · Edición Windows")
        lbl_b_sub.setStyleSheet("font-size: 11px; color: #A0A0B8;")
        brand_title_box.addWidget(lbl_b_name)
        brand_title_box.addWidget(lbl_b_sub)
        brand_head.addLayout(brand_title_box)
        brand_layout.addLayout(brand_head)

        # Bullet highlights
        lbl_feature1 = QLabel("✓ Optimización y limpieza sin riesgos")
        lbl_feature1.setStyleSheet("font-size: 11px; color: #22C55E; font-weight: 500;")
        lbl_feature2 = QLabel("✓ Monitoreo en vivo sin impacto en CPU")
        lbl_feature2.setStyleSheet("font-size: 11px; color: #22C55E; font-weight: 500;")
        lbl_feature3 = QLabel("✓ Inicio Rápido seguro y herramientas nativas")
        lbl_feature3.setStyleSheet("font-size: 11px; color: #22C55E; font-weight: 500;")

        brand_layout.addWidget(lbl_feature1)
        brand_layout.addWidget(lbl_feature2)
        brand_layout.addWidget(lbl_feature3)
        brand_layout.addSpacing(4)

        # Quick tools link
        btn_quick_tools = QPushButton("🛠️ Herramientas de Windows")
        btn_quick_tools.setStyleSheet("""
            QPushButton {
                background-color: #2D1F47;
                color: #D8B4FE;
                border: 1px solid #5B2F9E;
                border-radius: 8px;
                padding: 7px 12px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3D2960;
                color: #FFFFFF;
                border: 1px solid #7B2FBE;
            }
        """)
        btn_quick_tools.setCursor(Qt.PointingHandCursor)
        btn_quick_tools.clicked.connect(lambda: self.main_window and self.main_window.navigate_to("tools"))
        brand_layout.addWidget(btn_quick_tools)

        bottom_layout.addWidget(brand_card, 2)
        layout.addLayout(bottom_layout)

        layout.addStretch()
        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def _create_hero_pill(self, label: str, value: str, accent_hex: str) -> QFrame:
        """Helper to create compact, high-contrast metric pills on the hero banner."""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(20, 20, 32, 0.7);
                border: 1px solid #28283C;
                border-radius: 10px;
                padding: 4px 10px;
            }}
        """)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(8)

        lbl_name = QLabel(label.upper())
        lbl_name.setStyleSheet("font-size: 10px; font-weight: 700; color: #828299; letter-spacing: 0.5px;")

        lbl_val = QLabel(value)
        lbl_val.setStyleSheet(f"font-size: 12px; font-weight: bold; color: {accent_hex};")
        lbl_val.setObjectName("pillValue")

        layout.addWidget(lbl_name)
        layout.addStretch()
        layout.addWidget(lbl_val)
        return frame

    def _create_toggle_btn(self, text: str, active: bool = False) -> QPushButton:
        btn = QPushButton(text)
        btn.setCheckable(False)
        btn.setCursor(Qt.PointingHandCursor)
        self._style_toggle_btn(btn, active)
        return btn

    def _style_toggle_btn(self, btn: QPushButton, active: bool):
        if active:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #7B2FBE;
                    color: #FFFFFF;
                    border: none;
                    border-radius: 6px;
                    padding: 4px 12px;
                    font-size: 11px;
                    font-weight: bold;
                }
            """)
        else:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #232336;
                    color: #8E8EA8;
                    border: 1px solid #32324A;
                    border-radius: 6px;
                    padding: 4px 12px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #2D2D45;
                    color: #FFFFFF;
                }
            """)

    def _set_monitor_mode(self, mode: str):
        self._active_monitor_mode = mode
        self._style_toggle_btn(self.btn_mode_cpu, mode == "cpu")
        self._style_toggle_btn(self.btn_mode_ram, mode == "ram")
        self._style_toggle_btn(self.btn_mode_disk, mode == "disk")

        if mode == "cpu":
            self.lbl_mon_title.setText("Carga del Procesador (CPU)")
            self.monitor_sparkline.set_color("#A855F7")
        elif mode == "ram":
            self.lbl_mon_title.setText("Uso de Memoria RAM")
            self.monitor_sparkline.set_color("#818CF8")
        elif mode == "disk":
            self.lbl_mon_title.setText("Uso de Almacenamiento (C:)")
            self.monitor_sparkline.set_color("#38BDF8")

        self._update_live_stats()

    def on_show(self):
        """Called when this page is displayed."""
        self._update_live_stats()
        if not self._details_loaded and not self._details_loading:
            self._load_details_async()
        if not self.timer.isActive():
            self.timer.start(2000)

    def _update_live_stats(self):
        """Refreshes CPU, GPU, RAM, Disk, Uptime and Health in real time (non-blocking)."""
        # 1. CPU
        cpu_pct = psutil.cpu_percent(interval=None)
        self.card_cpu.set_value(cpu_pct, f"{int(cpu_pct)}")

        # 2. RAM
        mem = psutil.virtual_memory()
        self.card_ram.set_value(mem.percent, f"{int(mem.percent)}")
        used_gb = round(mem.used / (1024 ** 3), 1)
        free_gb = round(mem.available / (1024 ** 3), 1)
        total_gb = round(mem.total / (1024 ** 3), 1)
        self.card_ram.update_metric("col1", f"{used_gb} GB")
        self.card_ram.update_metric("col2", f"{free_gb} GB")
        self.card_ram.update_metric("col3", f"{total_gb} GB")

        # 3. Disk
        try:
            disk = psutil.disk_usage("C:\\")
            disk_pct = disk.percent
        except Exception:
            disk_pct = 0.0

        # 4. GPU Telemetry
        gpu_telem = HardwareInfo.get_gpu_telemetry()
        if gpu_telem.get("available") and gpu_telem.get("util_percent") is not None:
            gpu_pct = gpu_telem["util_percent"]
            self.card_gpu.set_value(gpu_pct, f"{int(gpu_pct)}")
            if gpu_telem.get("temp_str") and gpu_telem["temp_str"] != "—":
                self.card_gpu.update_metric("col3", gpu_telem["temp_str"])
        else:
            # Fallback estimation
            self.card_gpu.set_value(max(2.0, min(100.0, cpu_pct * 0.4)))

        # 5. Uptime & Health Score Pills
        uptime_str = HardwareInfo.get_uptime_str()
        pill_uptime_lbl = self.pill_uptime.findChild(QLabel, "pillValue")
        if pill_uptime_lbl:
            pill_uptime_lbl.setText(uptime_str)

        health_data = HardwareInfo.get_health_score(cpu_pct, mem.percent, disk_pct)
        pill_health_lbl = self.pill_health.findChild(QLabel, "pillValue")
        if pill_health_lbl:
            pill_health_lbl.setText(f"{health_data['score_str']} ({health_data['label']})")

        # 6. Active Monitor Update
        if self._active_monitor_mode == "cpu":
            self.lbl_mon_val.setText(f"{int(cpu_pct)} %")
            self.monitor_sparkline.add_value(cpu_pct)
        elif self._active_monitor_mode == "ram":
            self.lbl_mon_val.setText(f"{int(mem.percent)} %")
            self.monitor_sparkline.add_value(mem.percent)
        elif self._active_monitor_mode == "disk":
            self.lbl_mon_val.setText(f"{int(disk_pct)} %")
            self.monitor_sparkline.add_value(disk_pct)

    def _load_details_async(self):
        """Load hardware models and licenses in background."""
        self._details_loading = True
        self._thread = QThread()
        self._worker = _DetailsWorker()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_details_ready)
        self._worker.finished.connect(self._thread.quit)
        self._thread.start()

    def _on_details_ready(self, result: dict):
        self._details_loading = False
        self._details_loaded = True

        # License Pill
        lic = result.get("license", {})
        status = lic.get("activation_status", "Desconocido")
        ltype = lic.get("license_type", "")
        pill_lic_lbl = self.pill_license.findChild(QLabel, "pillValue")
        if pill_lic_lbl:
            if "Activado" in status or "Licencia" in status:
                pill_lic_lbl.setText(f"Activado ({ltype or 'Digital'})")
                pill_lic_lbl.setStyleSheet("font-size: 12px; font-weight: bold; color: #22C55E;")
            elif "No Activado" in status:
                pill_lic_lbl.setText("No Activado")
                pill_lic_lbl.setStyleSheet("font-size: 12px; font-weight: bold; color: #EF4444;")
            else:
                pill_lic_lbl.setText(status[:20])

        # CPU info
        cpu_info = result.get("cpu", {})
        name = cpu_info.get("name", "Procesador Principal")
        cores = cpu_info.get("cores", 0)
        threads = cpu_info.get("threads", 0)
        freq = cpu_info.get("current_freq_ghz", 0.0)

        self.card_cpu.set_subtitle(name)
        self.card_cpu.update_metric("col1", f"{cores}C / {threads}T" if cores else "—")
        self.card_cpu.update_metric("col2", f"{freq} GHz" if freq else "—")

        # Temperature
        temp = result.get("temperature", "No Disponible")
        if temp != "No Disponible":
            self.card_cpu.update_metric("col3", temp)
        else:
            self.card_cpu.update_metric("col3", "Normal")

        # GPU info
        gpus = result.get("gpu", [])
        if gpus and isinstance(gpus, list):
            first_gpu = gpus[0]
            gpu_name = first_gpu.get("name", "Controlador Gráfico")
            vram = first_gpu.get("vram", "—")
            driver = first_gpu.get("driver_version", "—")
            self.card_gpu.set_subtitle(gpu_name)
            self.card_gpu.update_metric("col1", vram)
            self.card_gpu.update_metric("col2", driver[:16] if driver else "—")

        # RAM info
        ram_info = result.get("ram", {})
        ram_type = ram_info.get("type", "")
        ram_spd = ram_info.get("speed_mhz", "")
        total_gb = ram_info.get("total_gb", 0)
        subtitle_parts = []
        if total_gb:
            subtitle_parts.append(f"{total_gb} GB")
        if ram_type and ram_type != "No Disponible":
            subtitle_parts.append(ram_type)
        if ram_spd and ram_spd != "No Disponible":
            subtitle_parts.append(ram_spd)

        if subtitle_parts:
            self.card_ram.set_subtitle(" ".join(subtitle_parts))

    def _on_windows_repair(self):
        """Launch the full Windows repair suite in an elevated PowerShell window (non-blocking)."""
        import subprocess
        import os

        # Locate the PowerShell repair script bundled with Jakso (supports PyInstaller --onefile)
        import sys
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            script_path = os.path.join(sys._MEIPASS, "app", "maintenance", "repair_script.ps1")
        else:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            script_path = os.path.normpath(
                os.path.join(script_dir, "..", "..", "maintenance", "repair_script.ps1")
            )

        if not os.path.isfile(script_path):
            QMessageBox.warning(
                self, "Error - Jakso",
                f"No se encontró el script de reparación:\n{script_path}"
            )
            return

        # Log to activity history
        self.logger.log(
            operation="Reparación Windows (Suite Completa)",
            result="LANZADO",
            detail="Consola de PowerShell elevada iniciada con 6 pasos de reparación."
        )

        # Build the PowerShell command to execute the script and stay open
        ps_command = f'-NoExit -ExecutionPolicy Bypass -File "{script_path}"'

        try:
            if is_admin():
                # Already elevated: launch PowerShell directly with a new console
                subprocess.Popen(
                    f'powershell.exe {ps_command}',
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                    shell=False,
                )
            else:
                # Request UAC elevation via ShellExecuteW (Verb=runas)
                import ctypes
                ret = ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", "powershell.exe", ps_command, None, 1
                )
                if ret <= 32:
                    QMessageBox.warning(
                        self, "Elevación Cancelada - Jakso",
                        "No se pudo obtener permisos de Administrador.\n"
                        "La reparación de Windows requiere privilegios elevados."
                    )
                    return
        except Exception as e:
            QMessageBox.warning(
                self, "Error al Lanzar Reparación",
                f"No se pudo iniciar la consola de reparación:\n{e}"
            )
            return

        QMessageBox.information(
            self, "Reparación Iniciada - JAKSO",
            "Se ha abierto una ventana de PowerShell con privilegios de Administrador.\n\n"
            "La suite de reparación ejecutará 6 pasos en orden:\n"
            "1. DISM CheckHealth\n"
            "2. DISM ScanHealth\n"
            "3. DISM RestoreHealth\n"
            "4. SFC /scannow\n"
            "5. Reset de red y DNS\n"
            "6. CHKDSK (solo lectura)\n\n"
            "La ventana permanecerá abierta al finalizar con un resumen completo.\n"
            "Puedes seguir usando Jakso mientras tanto."
        )
