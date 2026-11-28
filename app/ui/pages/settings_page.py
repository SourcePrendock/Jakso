"""
JAKSO - Settings Page (Configuración) — Refactored
Displays suite metadata and provides preferences reset.
Theme toggle is located permanently in the bottom-left sidebar.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QMessageBox, QScrollArea, QFrame
)
from PySide6.QtCore import Qt

from app.config.constants import (
    Colors, APP_FULL_NAME, APP_VERSION, APP_AUTHOR,
    THEME_DARK, THEME_LIGHT
)
from app.config.settings_manager import SettingsManager
from app.ui.widgets.base_widgets import (
    Card, PrimaryButton, DangerButton, SectionHeader, InfoRow
)


class SettingsPage(QWidget):
    """Application preferences and customization view."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.settings = SettingsManager()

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
            "Configuración de la Aplicación",
            "Consulta los detalles técnicos de la suite o restablece los valores predeterminados. "
            "El tema visual (Oscuro / Claro) se conmuta en cualquier momento desde la barra lateral inferior."
        ))

        # 1. Application Version & About Card
        app_card = Card("Información de la Suite")
        a_layout = app_card.content_layout
        a_layout.addWidget(InfoRow("Nombre:", APP_FULL_NAME))
        a_layout.addWidget(InfoRow("Versión:", APP_VERSION))
        a_layout.addWidget(InfoRow("Motor Gráfico:", "PySide6 (Qt 6.12 for Windows)"))
        a_layout.addWidget(InfoRow("Arquitectura:", "64-bit Native"))
        a_layout.addWidget(InfoRow("Ubicación de Configuración:", self.settings.config_dir))
        layout.addWidget(app_card)

        # 2. Reset Preferences Card
        reset_card = Card("Restaurar Configuración")
        r_layout = QHBoxLayout()
        btn_reset = DangerButton("Restablecer Valores Predeterminados")
        btn_reset.clicked.connect(self._on_reset_clicked)
        r_layout.addWidget(btn_reset)
        r_layout.addStretch()
        reset_card.content_layout.addLayout(r_layout)
        layout.addWidget(reset_card)

        layout.addStretch()
        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def on_show(self):
        pass

    def _on_reset_clicked(self):
        reply = QMessageBox.question(
            self,
            "Restablecer Configuración",
            "¿Deseas restaurar todas las opciones a sus valores predeterminados?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.settings.reset()
            if self.main_window:
                self.main_window.set_theme(THEME_DARK)
            QMessageBox.information(
                self,
                "Configuración Restablecida",
                "Se han restablecido los valores predeterminados de la aplicación."
            )
