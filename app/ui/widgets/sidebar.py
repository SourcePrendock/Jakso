"""
JAKSO - Sidebar Navigation Widget (with inline theme toggle)
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame
)
from PySide6.QtCore import Qt, Signal, QSize, QByteArray
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QPainter

from app.config.constants import NAV_ITEMS, APP_VERSION, Colors, THEME_DARK, THEME_LIGHT
from app.ui.widgets.icons import get_nav_icon_svg, get_jakso_logo_svg, get_jakso_logo_pixmap


class NavButton(QPushButton):
    """A sidebar navigation button with icon and label."""

    nav_clicked = Signal(str)

    def __init__(self, item_id: str, label: str, icon_name: str, parent=None):
        super().__init__(parent)
        self.item_id = item_id
        self.icon_name = icon_name
        self.setProperty("class", "nav-button")
        self.setProperty("active", "false")
        self.setText(f"  {label}")
        self.setFixedHeight(40)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(False)
        self.clicked.connect(lambda: self.nav_clicked.emit(self.item_id))
        self._update_icon(Colors.DARK_TEXT_SECONDARY)

    def _update_icon(self, color: str):
        svg_data = get_nav_icon_svg(self.icon_name, color, 18)
        renderer = QSvgRenderer(QByteArray(svg_data.encode()))
        pixmap = QPixmap(18, 18)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        self.setIcon(QIcon(pixmap))
        self.setIconSize(QSize(18, 18))

    def set_active(self, active: bool, theme: str = "dark"):
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        if active:
            self._update_icon("white")
        else:
            color = Colors.DARK_TEXT_SECONDARY if theme == "dark" else Colors.LIGHT_TEXT_SECONDARY
            self._update_icon(color)


class Sidebar(QWidget):
    """Left sidebar with logo, navigation, theme toggle, and version info."""

    page_changed = Signal(str)
    theme_toggle_requested = Signal(str)  # emits "dark" or "light"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(220)
        self._theme = "dark"
        self._buttons: dict[str, NavButton] = {}
        self._active_id = ""
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 12)
        layout.setSpacing(2)

        # Logo area
        logo_widget = QWidget()
        logo_widget.setObjectName("sidebarLogo")
        logo_layout = QVBoxLayout(logo_widget)
        logo_layout.setContentsMargins(8, 16, 8, 16)
        logo_layout.setAlignment(Qt.AlignCenter)
        logo_layout.setSpacing(6)

        logo_label = QLabel()
        logo_label.setPixmap(get_jakso_logo_pixmap(48, rounded=True, border=True))
        logo_label.setAlignment(Qt.AlignCenter)
        logo_layout.addWidget(logo_label)

        app_name = QLabel("JAKSO")
        app_name.setObjectName("sidebarAppName")
        app_name.setAlignment(Qt.AlignCenter)
        logo_layout.addWidget(app_name)

        version_label = QLabel(f"v{APP_VERSION}")
        version_label.setObjectName("sidebarVersion")
        version_label.setAlignment(Qt.AlignCenter)
        logo_layout.addWidget(version_label)

        layout.addWidget(logo_widget)

        # Separator
        sep = QFrame()
        sep.setProperty("class", "nav-separator")
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(1)
        layout.addWidget(sep)
        layout.addSpacing(8)

        # Navigation buttons (scrollable)
        nav_scroll = QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        nav_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        nav_scroll.setFrameShape(QFrame.NoFrame)

        nav_widget = QWidget()
        nav_layout = QVBoxLayout(nav_widget)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(2)

        for item in NAV_ITEMS:
            btn = NavButton(item["id"], item["label"], item["icon"])
            btn.nav_clicked.connect(self._on_nav_clicked)
            self._buttons[item["id"]] = btn
            nav_layout.addWidget(btn)

        nav_layout.addStretch()
        nav_scroll.setWidget(nav_widget)
        layout.addWidget(nav_scroll, 1)

        # Separator before theme toggle
        sep2 = QFrame()
        sep2.setProperty("class", "nav-separator")
        sep2.setFrameShape(QFrame.HLine)
        sep2.setFixedHeight(1)
        layout.addWidget(sep2)
        layout.addSpacing(6)

        # Theme toggle row
        theme_lbl = QLabel("Tema")
        theme_lbl.setAlignment(Qt.AlignCenter)
        theme_lbl.setStyleSheet("color: #6B6B85; font-size: 11px; background: transparent;")
        layout.addWidget(theme_lbl)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(6)
        theme_row.setContentsMargins(4, 0, 4, 4)

        self.btn_dark_theme = QPushButton("🌙 Oscuro")
        self.btn_dark_theme.setFixedHeight(30)
        self.btn_dark_theme.setProperty("class", "theme-btn-active")
        self.btn_dark_theme.setCursor(Qt.PointingHandCursor)
        self.btn_dark_theme.clicked.connect(lambda: self._on_theme_btn(THEME_DARK))

        self.btn_light_theme = QPushButton("☀️ Claro")
        self.btn_light_theme.setFixedHeight(30)
        self.btn_light_theme.setProperty("class", "theme-btn")
        self.btn_light_theme.setCursor(Qt.PointingHandCursor)
        self.btn_light_theme.clicked.connect(lambda: self._on_theme_btn(THEME_LIGHT))

        theme_row.addWidget(self.btn_dark_theme)
        theme_row.addWidget(self.btn_light_theme)
        layout.addLayout(theme_row)

    def _on_nav_clicked(self, item_id: str):
        self.set_active(item_id)
        self.page_changed.emit(item_id)

    def _on_theme_btn(self, theme: str):
        self._update_theme_buttons(theme)
        self.theme_toggle_requested.emit(theme)

    def _update_theme_buttons(self, active_theme: str):
        if active_theme == THEME_DARK:
            self.btn_dark_theme.setStyleSheet(
                f"background-color: {Colors.PRIMARY}; color: white; border: none; border-radius: 6px; font-size: 11px; padding: 4px 8px;"
            )
            self.btn_light_theme.setStyleSheet(
                "background-color: transparent; color: #6B6B85; border: 1px solid #35355A; border-radius: 6px; font-size: 11px; padding: 4px 8px;"
            )
        else:
            self.btn_light_theme.setStyleSheet(
                f"background-color: {Colors.PRIMARY}; color: white; border: none; border-radius: 6px; font-size: 11px; padding: 4px 8px;"
            )
            self.btn_dark_theme.setStyleSheet(
                "background-color: transparent; color: #5A5A72; border: 1px solid #E0E0E8; border-radius: 6px; font-size: 11px; padding: 4px 8px;"
            )

    def set_active(self, item_id: str):
        """Set the active navigation item."""
        for btn_id, btn in self._buttons.items():
            btn.set_active(btn_id == item_id, self._theme)
        self._active_id = item_id

    def update_theme(self, theme: str):
        """Update icons and theme buttons when theme changes."""
        self._theme = theme
        for btn_id, btn in self._buttons.items():
            btn.set_active(btn_id == self._active_id, theme)
        self._update_theme_buttons(theme)
