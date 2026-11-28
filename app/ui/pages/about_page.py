"""
JAKSO - About and System Hardware Information Page (Async Loading)
Presents verified hardware telemetry with structured cards and clipboard copy function.
Queries hardware asynchronously in a QThread to prevent UI freeze.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
    QScrollArea, QFrame, QMessageBox, QApplication, QPushButton
)
from PySide6.QtCore import Qt, QThread, QObject, Signal

from app.config.constants import Colors, APP_FULL_NAME, APP_VERSION
from app.ui.widgets.base_widgets import (
    Card, InfoRow, SectionHeader, PrimaryButton, StatusBadge
)
from app.hardware.hardware_info import HardwareInfo


class _HardwareWorker(QObject):
    done = Signal(dict)

    def run(self):
        result = {
            "system": HardwareInfo.get_system_info(),
            "cpu": HardwareInfo.get_cpu_info(),
            "ram": HardwareInfo.get_ram_info(),
            "gpu": HardwareInfo.get_gpu_info(),
            "mac": HardwareInfo.get_mac_addresses(),
            "storage": HardwareInfo.get_storage_info(),
        }
        self.done.emit(result)


class AboutPage(QWidget):
    """Detailed hardware specifications and computer identification."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.cached_info = {}
        self._data_loaded = False
        self._loading = False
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

        # Header with copy button and refresh
        header_row = QHBoxLayout()
        header_row.addWidget(SectionHeader(
            "Información Detallada del Equipo",
            f"{APP_FULL_NAME} - Versión {APP_VERSION}"
        ), 1)

        self.btn_refresh = QPushButton("🔄 Actualizar")
        self.btn_refresh.clicked.connect(self._refresh_hardware)
        header_row.addWidget(self.btn_refresh)

        self.btn_copy = PrimaryButton("📋 Copiar Información al Portapapeles")
        self.btn_copy.clicked.connect(self._copy_to_clipboard)
        header_row.addWidget(self.btn_copy)
        layout.addLayout(header_row)

        self.lbl_loading_status = QLabel("Consultando componentes de hardware en segundo plano...")
        self.lbl_loading_status.setProperty("class", "text-muted")
        layout.addWidget(self.lbl_loading_status)

        grid = QGridLayout()
        grid.setSpacing(14)

        # Card 1: Equipo y Sistema
        card_sys = Card("Información del Equipo y Sistema Operativo")
        self.row_sys_mfg = InfoRow("Fabricante del Equipo:")
        self.row_sys_model = InfoRow("Modelo Exacto:")
        self.row_sys_serial = InfoRow("Número de Serie (Serial):")
        self.row_sys_name = InfoRow("Nombre del Dispositivo:")
        self.row_sys_os = InfoRow("Versión de Windows:")
        self.row_sys_build = InfoRow("Compilación (Build):")
        self.row_sys_arch = InfoRow("Arquitectura:")

        card_sys.content_layout.addWidget(self.row_sys_mfg)
        card_sys.content_layout.addWidget(self.row_sys_model)
        card_sys.content_layout.addWidget(self.row_sys_serial)
        card_sys.content_layout.addWidget(self.row_sys_name)
        card_sys.content_layout.addWidget(self.row_sys_os)
        card_sys.content_layout.addWidget(self.row_sys_build)
        card_sys.content_layout.addWidget(self.row_sys_arch)
        grid.addWidget(card_sys, 0, 0)

        # Card 2: Procesador (CPU)
        card_cpu = Card("Procesador (CPU)")
        self.row_cpu_name = InfoRow("Modelo del Procesador:")
        self.row_cpu_mfg = InfoRow("Fabricante:")
        self.row_cpu_cores = InfoRow("Núcleos Físicos:")
        self.row_cpu_threads = InfoRow("Hilos de Procesamiento:")
        self.row_cpu_freq = InfoRow("Frecuencia Base:")

        card_cpu.content_layout.addWidget(self.row_cpu_name)
        card_cpu.content_layout.addWidget(self.row_cpu_mfg)
        card_cpu.content_layout.addWidget(self.row_cpu_cores)
        card_cpu.content_layout.addWidget(self.row_cpu_threads)
        card_cpu.content_layout.addWidget(self.row_cpu_freq)
        grid.addWidget(card_cpu, 0, 1)

        # Card 3: Memoria RAM
        card_ram = Card("Memoria RAM")
        self.row_ram_total = InfoRow("Capacidad Total:")
        self.row_ram_avail = InfoRow("Memoria Disponible:")
        self.row_ram_used = InfoRow("Memoria en Uso:")
        self.row_ram_speed = InfoRow("Velocidad de Reloj:")
        self.row_ram_type = InfoRow("Tipo de Memoria:")

        card_ram.content_layout.addWidget(self.row_ram_total)
        card_ram.content_layout.addWidget(self.row_ram_avail)
        card_ram.content_layout.addWidget(self.row_ram_used)
        card_ram.content_layout.addWidget(self.row_ram_speed)
        card_ram.content_layout.addWidget(self.row_ram_type)
        grid.addWidget(card_ram, 1, 0)

        # Card 4: Adaptador Gráfico (GPU)
        card_gpu = Card("Gráficos (GPU)")
        self.row_gpu_name = InfoRow("Modelo de GPU:")
        self.row_gpu_mfg = InfoRow("Fabricante:")
        self.row_gpu_vram = InfoRow("Memoria de Video (VRAM):")
        self.row_gpu_driver = InfoRow("Versión del Controlador:")

        card_gpu.content_layout.addWidget(self.row_gpu_name)
        card_gpu.content_layout.addWidget(self.row_gpu_mfg)
        card_gpu.content_layout.addWidget(self.row_gpu_vram)
        card_gpu.content_layout.addWidget(self.row_gpu_driver)
        grid.addWidget(card_gpu, 1, 1)

        # Card 5: Direcciones MAC (Solo Físicas)
        card_mac = Card("Direcciones MAC Físicas")
        self.row_mac_eth = InfoRow("Ethernet MAC:")
        self.row_mac_wifi = InfoRow("Wi-Fi MAC:")

        card_mac.content_layout.addWidget(self.row_mac_eth)
        card_mac.content_layout.addWidget(self.row_mac_wifi)
        grid.addWidget(card_mac, 2, 0)

        # Card 6: Almacenamiento
        card_disk = Card("Unidades de Almacenamiento")
        self.disk_layout = QVBoxLayout()
        card_disk.content_layout.addLayout(self.disk_layout)
        grid.addWidget(card_disk, 2, 1)

        layout.addLayout(grid)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def on_show(self):
        """Loads hardware specs asynchronously on first visit."""
        if not self._data_loaded and not self._loading:
            self._start_async_load()

    def _refresh_hardware(self):
        self._start_async_load(force_refresh=True)

    def _start_async_load(self, force_refresh=False):
        self._loading = True
        self.lbl_loading_status.setVisible(True)
        self.lbl_loading_status.setText("Consultando componentes de hardware en segundo plano...")
        self.btn_refresh.setEnabled(False)

        self._thread = QThread()
        self._worker = _HardwareWorker()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.done.connect(self._on_hardware_ready)
        self._worker.done.connect(self._thread.quit)
        self._thread.start()

    def _on_hardware_ready(self, data: dict):
        self._loading = False
        self._data_loaded = True
        self.btn_refresh.setEnabled(True)
        self.lbl_loading_status.setVisible(False)

        # System
        sys_info = data.get("system", {})
        self.row_sys_mfg.set_value(sys_info.get("manufacturer", "No Disponible"))
        self.row_sys_model.set_value(sys_info.get("model", "No Disponible"))
        self.row_sys_serial.set_value(sys_info.get("serial_number", "No Disponible"))
        self.row_sys_name.set_value(sys_info.get("device_name", "No Disponible"))
        self.row_sys_os.set_value(sys_info.get("os_name", "Windows"))
        self.row_sys_build.set_value(sys_info.get("os_build", "No Disponible"))
        self.row_sys_arch.set_value(sys_info.get("architecture", "x64"))

        # CPU
        cpu_info = data.get("cpu", {})
        self.row_cpu_name.set_value(cpu_info.get("name", "No Disponible"))
        self.row_cpu_mfg.set_value(cpu_info.get("manufacturer", "No Disponible"))
        self.row_cpu_cores.set_value(str(cpu_info.get("cores", "No Disponible")))
        self.row_cpu_threads.set_value(str(cpu_info.get("threads", "No Disponible")))
        freq = cpu_info.get("current_freq_ghz", 0)
        self.row_cpu_freq.set_value(f"{freq} GHz" if freq > 0 else "No Disponible")

        # RAM
        ram_info = data.get("ram", {})
        self.row_ram_total.set_value(f"{ram_info.get('total_gb', 0)} GB")
        self.row_ram_avail.set_value(f"{ram_info.get('available_gb', 0)} GB")
        self.row_ram_used.set_value(f"{ram_info.get('used_gb', 0)} GB ({ram_info.get('usage_percent', 0)}%)")
        self.row_ram_speed.set_value(str(ram_info.get("speed_mhz", "No Disponible")))
        self.row_ram_type.set_value(str(ram_info.get("type", "No Disponible")))

        # GPU
        gpus = data.get("gpu", [])
        if gpus:
            primary_gpu = gpus[0]
            self.row_gpu_name.set_value(primary_gpu.get("name", "No Disponible"))
            self.row_gpu_mfg.set_value(primary_gpu.get("manufacturer", "No Disponible"))
            self.row_gpu_vram.set_value(primary_gpu.get("vram", "No Disponible"))
            self.row_gpu_driver.set_value(primary_gpu.get("driver_version", "No Disponible"))

        # MAC Addresses
        mac_info = data.get("mac", {})
        self.row_mac_eth.set_value(mac_info.get("ethernet_mac", "Sin Mac"))
        self.row_mac_wifi.set_value(mac_info.get("wifi_mac", "Sin Mac"))

        # Storage
        while self.disk_layout.count():
            item = self.disk_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        drives = data.get("storage", [])
        for idx, d in enumerate(drives):
            model = d.get("model", "Disco")
            dtype = d.get("type", "")
            total = d.get("total_gb", 0)
            used = d.get("used_gb", 0)
            free = d.get("free_gb", 0)
            pct = d.get("percent", 0)
            label = f"{model} ({dtype})" if dtype and dtype != "No Disponible" else model
            val_str = f"{total} GB totales (Ocupado: {used} GB, Libre: {free} GB - {pct}%)"
            self.disk_layout.addWidget(InfoRow(f"Unidad {idx + 1}:", f"{label}\n{val_str}"))

        self.cached_info = data

    def _copy_to_clipboard(self):
        text_lines = [
            f"=== {APP_FULL_NAME} - ESPECIFICACIONES DEL EQUIPO ===",
            "",
            "[SISTEMA]",
            f"Fabricante: {self.row_sys_mfg.value()}",
            f"Modelo: {self.row_sys_model.value()}",
            f"Número de Serie: {self.row_sys_serial.value()}",
            f"Nombre de Dispositivo: {self.row_sys_name.value()}",
            f"Sistema Operativo: {self.row_sys_os.value()}",
            f"Compilación (Build): {self.row_sys_build.value()}",
            f"Arquitectura: {self.row_sys_arch.value()}",
            "",
            "[PROCESADOR]",
            f"CPU: {self.row_cpu_name.value()}",
            f"Fabricante: {self.row_cpu_mfg.value()}",
            f"Núcleos: {self.row_cpu_cores.value()}",
            f"Hilos: {self.row_cpu_threads.value()}",
            f"Frecuencia: {self.row_cpu_freq.value()}",
            "",
            "[MEMORIA RAM]",
            f"Total: {self.row_ram_total.value()}",
            f"Disponible: {self.row_ram_avail.value()}",
            f"En Uso: {self.row_ram_used.value()}",
            f"Velocidad: {self.row_ram_speed.value()}",
            f"Tipo: {self.row_ram_type.value()}",
            "",
            "[GRÁFICOS (GPU)]",
            f"GPU: {self.row_gpu_name.value()}",
            f"Fabricante: {self.row_gpu_mfg.value()}",
            f"VRAM: {self.row_gpu_vram.value()}",
            f"Controlador: {self.row_gpu_driver.value()}",
            "",
            "[DIRECCIONES MAC FÍSICAS]",
            f"Ethernet MAC: {self.row_mac_eth.value()}",
            f"Wi-Fi MAC: {self.row_mac_wifi.value()}",
            ""
        ]

        clipboard = QApplication.clipboard()
        clipboard.setText("\n".join(text_lines))
        QMessageBox.information(
            self,
            "Copiado",
            "La información del equipo ha sido copiada al portapapeles con éxito."
        )
