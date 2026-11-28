"""
JAKSO - Activity Log Page (Historial de Operaciones) — Refined Table Aesthetics
Displays history of all executed maintenance tasks, durations, and errors, with TXT export.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton, QFileDialog,
    QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont

from app.config.constants import Colors
from app.ui.widgets.base_widgets import (
    Card, PrimaryButton, DangerButton, SectionHeader
)
from app.utils.activity_log import ActivityLog


class ActivityLogPage(QWidget):
    """Operation audit trail table with TXT export."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.logger = ActivityLog()

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(14)

        layout.addWidget(SectionHeader(
            "Historial de Operaciones y Auditoría",
            "Registro cronológico detallado de todas las tareas ejecutadas por Jakso con duraciones y estados."
        ))

        # Controls bar
        controls_card = Card()
        c_layout = QHBoxLayout()
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.setSpacing(12)

        btn_export = PrimaryButton("💾 Exportar Informe en TXT")
        btn_export.clicked.connect(self._on_export_txt)

        btn_refresh = QPushButton("Actualizar")
        btn_refresh.clicked.connect(self.refresh_log)

        btn_clear = DangerButton("Limpiar Historial")
        btn_clear.clicked.connect(self._on_clear_log)

        c_layout.addWidget(btn_export)
        c_layout.addWidget(btn_refresh)
        c_layout.addStretch()
        c_layout.addWidget(btn_clear)

        controls_card.content_layout.addLayout(c_layout)
        layout.addWidget(controls_card)

        # Refined Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Fecha y Hora", "Operación", "Resultado", "Duración", "Detalle / Registro Técnico"
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setShowGrid(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        self.table.setColumnWidth(2, 100)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        self.table.setColumnWidth(3, 90)
        header.setSectionResizeMode(4, QHeaderView.Stretch)

        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table, 1)

        self.lbl_count = QLabel("Total: 0 registros guardados")
        self.lbl_count.setProperty("class", "text-muted")
        layout.addWidget(self.lbl_count)

    def on_show(self):
        self.refresh_log()

    def refresh_log(self):
        entries = self.logger.get_all_entries()
        self.table.setRowCount(len(entries))

        bold_font = QFont()
        bold_font.setBold(True)

        for row, entry in enumerate(entries):
            # Timestamp
            ts = entry.get("timestamp", "")[:19].replace("T", " ")
            item_ts = QTableWidgetItem(ts)
            item_ts.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)

            # Operation
            item_op = QTableWidgetItem(entry.get("operation", ""))
            item_op.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            item_op.setFont(bold_font)

            # Result
            res = entry.get("result", "OK")
            item_res = QTableWidgetItem(f" {res} ")
            item_res.setTextAlignment(Qt.AlignCenter)
            item_res.setFont(bold_font)
            if res.upper() == "OK":
                item_res.setForeground(QColor("#22C55E"))
            elif "ADVERT" in res.upper():
                item_res.setForeground(QColor("#F59E0B"))
            else:
                item_res.setForeground(QColor("#EF4444"))

            # Duration
            dur = entry.get("duration_seconds", 0)
            dur_str = f"{dur}s" if dur > 0 else "< 0.1s"
            item_dur = QTableWidgetItem(dur_str)
            item_dur.setTextAlignment(Qt.AlignCenter)
            item_dur.setForeground(QColor("#A0A0B8"))

            # Detail / Error
            detail = entry.get("detail", "")
            err = entry.get("error", "")
            combined = f"{detail} | Error: {err}" if err else detail
            item_det = QTableWidgetItem(combined)
            item_det.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            item_det.setToolTip(combined)

            self.table.setItem(row, 0, item_ts)
            self.table.setItem(row, 1, item_op)
            self.table.setItem(row, 2, item_res)
            self.table.setItem(row, 3, item_dur)
            self.table.setItem(row, 4, item_det)

        self.lbl_count.setText(f"Total: {len(entries)} actividades registradas.")

    def _on_export_txt(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar Historial",
            "Jakso_Historial_Mantenimiento.txt",
            "Archivos de Texto (*.txt)"
        )
        if path:
            ok = self.logger.export_txt(path)
            if ok:
                QMessageBox.information(self, "Exportación Exitosa", f"Historial exportado correctamente a:\n{path}")
            else:
                QMessageBox.warning(self, "Error al Exportar", "No fue posible guardar el archivo de texto.")

    def _on_clear_log(self):
        reply = QMessageBox.question(
            self,
            "Limpiar Historial",
            "¿Estás seguro de que deseas vaciar todos los registros del historial?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.logger.clear()
            self.refresh_log()
