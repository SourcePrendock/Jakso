"""
JAKSO - Deep Clean Page (Limpieza Profunda)
Categorized analysis and safe removal of cache and temporary files.
Never affects browser history, passwords, cookies, or user documents.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
    QScrollArea, QFrame, QMessageBox, QCheckBox, QPushButton,
    QProgressBar, QApplication
)
from PySide6.QtCore import Qt

from app.config.constants import Colors
from app.ui.widgets.base_widgets import (
    Card, ActionCard, PrimaryButton, DangerButton, SuccessButton,
    SectionHeader, StatusBadge
)
from app.maintenance.temp_cleaner import TempCleaner
from app.utils.activity_log import ActivityLog
from app.utils.helpers import format_bytes


class DeepCleanPage(QWidget):
    """Categorized junk and cache scanner and cleaner."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.logger = ActivityLog()
        self.category_checkboxes = {}
        self.category_labels = {}
        self.scan_results = {}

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

        layout.addWidget(SectionHeader(
            "Módulo de Limpieza Avanzada y Caché",
            "Inspecciona y depura archivos redundantes respetando documentos personales y datos de navegación"
        ))

        # Top Summary Card
        summary_card = Card()
        s_layout = QHBoxLayout()
        s_layout.setContentsMargins(10, 10, 10, 10)

        info_box = QVBoxLayout()
        self.lbl_total_scanned = QLabel("Espacio Recuperable: —")
        self.lbl_total_scanned.setStyleSheet("font-size: 20px; font-weight: bold; color: #FFFFFF;")
        self.lbl_total_count = QLabel("Haz clic en 'Analizar Sistema' para calcular el espacio disponible para limpieza.")
        self.lbl_total_count.setProperty("class", "card-subtitle")
        info_box.addWidget(self.lbl_total_scanned)
        info_box.addWidget(self.lbl_total_count)
        s_layout.addLayout(info_box, 1)

        btn_box = QHBoxLayout()
        self.btn_scan = PrimaryButton("🔍 Analizar Sistema")
        self.btn_scan.clicked.connect(self._on_scan_clicked)

        self.btn_clean = DangerButton("🧹 Limpiar Seleccionados")
        self.btn_clean.clicked.connect(self._on_clean_clicked)
        self.btn_clean.setEnabled(False)

        btn_box.addWidget(self.btn_scan)
        btn_box.addWidget(self.btn_clean)
        s_layout.addLayout(btn_box)

        summary_card.content_layout.addLayout(s_layout)
        layout.addWidget(summary_card)

        # Categories list
        layout.addWidget(SectionHeader("Categorías de Limpieza Disponibles"))

        categories_card = Card()
        cat_layout = QVBoxLayout()
        cat_layout.setSpacing(12)

        # Select all / none bar
        select_bar = QHBoxLayout()
        btn_sel_all = QPushButton("Seleccionar Todo")
        btn_sel_all.clicked.connect(lambda: self._set_all_checkboxes(True))
        btn_sel_none = QPushButton("Deseleccionar Todo")
        btn_sel_none.clicked.connect(lambda: self._set_all_checkboxes(False))
        select_bar.addWidget(btn_sel_all)
        select_bar.addWidget(btn_sel_none)
        select_bar.addStretch()
        cat_layout.addLayout(select_bar)

        for cat_id, cat_info in TempCleaner.CATEGORIES.items():
            item_row = QHBoxLayout()
            chk = QCheckBox(cat_info["name"])
            chk.setChecked(cat_info.get("default", True))
            self.category_checkboxes[cat_id] = chk

            lbl_desc = QLabel(cat_info["description"])
            lbl_desc.setProperty("class", "text-muted")

            lbl_size = QLabel("—")
            lbl_size.setMinimumWidth(80)
            lbl_size.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.category_labels[cat_id] = lbl_size

            item_row.addWidget(chk, 2)
            item_row.addWidget(lbl_desc, 3)
            item_row.addWidget(lbl_size, 1)

            cat_layout.addLayout(item_row)

        categories_card.content_layout.addLayout(cat_layout)
        layout.addWidget(categories_card)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def on_show(self):
        pass

    def _set_all_checkboxes(self, checked: bool):
        for chk in self.category_checkboxes.values():
            chk.setChecked(checked)

    def _on_scan_clicked(self):
        self.btn_scan.setEnabled(False)
        self.btn_scan.setText("Analizando...")
        QApplication.processEvents()

        try:
            results = TempCleaner.scan_all()
            self.scan_results = results

            total_str = results.get("total_size_str", "0 B")
            total_files = results.get("total_files", 0)

            self.lbl_total_scanned.setText(f"Espacio Recuperable: {total_str}")
            self.lbl_total_count.setText(f"Se encontraron {total_files} archivos prescindibles en el equipo.")

            for cat_id, data in results["categories"].items():
                if cat_id in self.category_labels:
                    self.category_labels[cat_id].setText(data["size_str"])

            self.btn_clean.setEnabled(results["total_bytes"] > 0)
        finally:
            self.btn_scan.setEnabled(True)
            self.btn_scan.setText("🔍 Analizar Sistema")

    def _on_clean_clicked(self):
        selected_cats = [
            cat_id for cat_id, chk in self.category_checkboxes.items()
            if chk.isChecked()
        ]

        if not selected_cats:
            QMessageBox.information(self, "Sin Selección", "Por favor selecciona al menos una categoría para limpiar.")
            return

        reply = QMessageBox.question(
            self,
            "Confirmar Limpieza Avanzada",
            f"Se procederá a limpiar {len(selected_cats)} categorías seleccionadas.\n\n"
            "Esta operación eliminará únicamente archivos temporales, cachés y reportes prescindibles.\n"
            "No se tocarán documentos personales ni sesiones de navegadores.\n\n¿Deseas continuar?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.btn_clean.setEnabled(False)
            self.btn_clean.setText("Limpiando...")
            QApplication.processEvents()

            try:
                res = TempCleaner.clean_selected(selected_cats)
                self.logger.log(
                    "Limpieza Profunda",
                    "OK",
                    f"Liberados {res['total_freed_str']} ({res['total_files_deleted']} archivos)."
                )

                msg = (
                    f"Limpieza completada exitosamente:\n\n"
                    f"• Espacio recuperado: {res['total_freed_str']}\n"
                    f"• Archivos eliminados: {res['total_files_deleted']}\n"
                    f"• Archivos en uso omitidos de forma segura: {res['total_skipped']}"
                )
                QMessageBox.information(self, "Limpieza Finalizada", msg)
                self._on_scan_clicked()
            finally:
                self.btn_clean.setEnabled(True)
                self.btn_clean.setText("🧹 Limpiar Seleccionados")

