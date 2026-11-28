"""
JAKSO - Process Manager Page
Inspired by Microsoft PC Manager. Displays active processes with sorting, search,
system protection flags, and safe termination.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QLineEdit, QPushButton,
    QMessageBox, QComboBox
)
from PySide6.QtCore import Qt

from app.config.constants import Colors
from app.ui.widgets.base_widgets import (
    Card, PrimaryButton, DangerButton, SectionHeader, StatusBadge
)
from app.core.process_manager import ProcessManager
from app.utils.activity_log import ActivityLog


class ProcessesPage(QWidget):
    """Process table with CPU/RAM metrics and termination controls."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.logger = ActivityLog()
        self.processes_cache = []

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(14)

        # Header
        layout.addWidget(SectionHeader(
            "Administrador de Procesos",
            "Supervisa el consumo individual de recursos y finaliza tareas con alto consumo"
        ))

        # Filter & Action Controls Bar
        controls_card = Card()
        c_layout = QHBoxLayout()
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.setSpacing(12)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Buscar proceso por nombre o PID...")
        self.txt_search.textChanged.connect(self._filter_table)
        c_layout.addWidget(self.txt_search, 1)

        self.combo_sort = QComboBox()
        self.combo_sort.addItem("Ordenar por Memoria RAM", "memory")
        self.combo_sort.addItem("Ordenar por Consumo CPU", "cpu")
        self.combo_sort.addItem("Ordenar por Nombre", "name")
        self.combo_sort.addItem("Ordenar por PID", "pid")
        self.combo_sort.currentIndexChanged.connect(self._on_sort_changed)
        c_layout.addWidget(self.combo_sort)

        btn_refresh = PrimaryButton("Actualizar")
        btn_refresh.clicked.connect(self.refresh_processes)
        c_layout.addWidget(btn_refresh)

        self.btn_terminate = DangerButton("Finalizar Tarea")
        self.btn_terminate.clicked.connect(self._on_terminate_selected)
        c_layout.addWidget(self.btn_terminate)

        controls_card.content_layout.addLayout(c_layout)
        layout.addWidget(controls_card)

        # Process Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "PID", "Nombre del Proceso", "CPU %", "Memoria RAM", "Estado", "Protección"
        ])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table, 1)

        # Footer info
        self.lbl_summary = QLabel("Total: 0 procesos cargados")
        self.lbl_summary.setProperty("class", "text-muted")
        layout.addWidget(self.lbl_summary)

    def on_show(self):
        self.refresh_processes()

    def _on_sort_changed(self):
        self.refresh_processes()

    def refresh_processes(self):
        sort_by = self.combo_sort.currentData() or "memory"
        self.processes_cache = ProcessManager.get_processes(sort_by=sort_by)
        self._filter_table()

    def _filter_table(self):
        query = self.txt_search.text().strip().lower()
        self.table.setRowCount(0)

        filtered = [
            p for p in self.processes_cache
            if query in p["name"].lower() or query in str(p["pid"])
        ] if query else self.processes_cache

        self.table.setRowCount(len(filtered))

        for row, p in enumerate(filtered):
            # PID
            item_pid = QTableWidgetItem(str(p["pid"]))
            item_pid.setTextAlignment(Qt.AlignCenter)
            item_pid.setData(Qt.UserRole, p["pid"])

            # Name
            item_name = QTableWidgetItem(p["name"])

            # CPU
            item_cpu = QTableWidgetItem(f"{p['cpu_percent']}%")
            item_cpu.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            # RAM
            item_ram = QTableWidgetItem(p["memory_str"])
            item_ram.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            # Status
            item_status = QTableWidgetItem(p["status"].capitalize())
            item_status.setTextAlignment(Qt.AlignCenter)

            # Protected flag
            prot_str = "Protegido" if p["is_protected"] else "Normal"
            item_prot = QTableWidgetItem(prot_str)
            item_prot.setTextAlignment(Qt.AlignCenter)
            if p["is_protected"]:
                item_prot.setForeground(Qt.cyan)

            self.table.setItem(row, 0, item_pid)
            self.table.setItem(row, 1, item_name)
            self.table.setItem(row, 2, item_cpu)
            self.table.setItem(row, 3, item_ram)
            self.table.setItem(row, 4, item_status)
            self.table.setItem(row, 5, item_prot)

        self.lbl_summary.setText(f"Mostrando {len(filtered)} de {len(self.processes_cache)} procesos activos.")

    def _on_terminate_selected(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Seleccionar Proceso", "Por favor selecciona un proceso de la lista.")
            return

        pid_item = self.table.item(selected_row, 0)
        name_item = self.table.item(selected_row, 1)
        prot_item = self.table.item(selected_row, 5)

        if not pid_item or not name_item:
            return

        pid = int(pid_item.data(Qt.UserRole))
        name = name_item.text()
        is_protected = (prot_item.text() == "Protegido")

        if is_protected:
            QMessageBox.warning(
                self,
                "Proceso Protegido",
                f"No es posible finalizar '{name}' (PID: {pid}) porque es un proceso esencial de Windows."
            )
            return

        reply = QMessageBox.question(
            self,
            "Confirmar Finalización de Tarea",
            f"¿Estás seguro de que deseas finalizar el proceso:\n\n'{name}' (PID: {pid})?\n\nLos datos no guardados de esta aplicación podrían perderse.",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            ok, msg = ProcessManager.terminate_process(pid)
            self.logger.log(f"Finalizar Proceso {name} ({pid})", "OK" if ok else "ERROR", msg)
            if ok:
                self.refresh_processes()
                QMessageBox.information(self, "Proceso Finalizado", msg)
            else:
                QMessageBox.warning(self, "Error al Finalizar", msg)

