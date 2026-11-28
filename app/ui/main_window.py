"""
JAKSO - Main Window (Refactored: Lazy Loading, No Blocking)
Central window with sidebar navigation and stacked content pages.
Pages are only instantiated/loaded when first visited.
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QLabel, QApplication, QMessageBox
)
from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QPainter

from app.config.constants import APP_FULL_NAME, THEME_DARK, THEME_LIGHT, NAV_ITEMS
from app.config.settings_manager import SettingsManager
from app.themes.theme_engine import ThemeEngine
from app.ui.widgets.sidebar import Sidebar
from app.ui.widgets.icons import get_jakso_logo_svg, get_jakso_logo_pixmap


class MainWindow(QMainWindow):
    """Main application window with lazy-loaded pages."""

    def __init__(self):
        super().__init__()
        self.settings = SettingsManager()
        self._pages = {}           # Instantiated pages
        self._page_classes = {}    # Lazy references
        self._current_page_id = ""
        self._nav_generation = 0
        self._setup_window()
        self._setup_ui()
        self._register_pages()
        self._apply_theme(self.settings.theme)

        # Show initial page — dashboard only
        self.sidebar.set_active("dashboard")
        self._show_page("dashboard")

    def _setup_window(self):
        """Configure the main window."""
        self.setWindowTitle(APP_FULL_NAME)
        self.setMinimumSize(1100, 700)
        self.resize(1280, 800)
        self.setWindowIcon(QIcon(get_jakso_logo_pixmap(64, rounded=True, border=False)))

    def _setup_ui(self):
        """Build the main UI layout."""
        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self.sidebar = Sidebar()
        self.sidebar.page_changed.connect(self._show_page)
        self.sidebar.theme_toggle_requested.connect(self._on_sidebar_theme_toggle)
        main_layout.addWidget(self.sidebar)

        # Content area
        content_widget = QWidget()
        content_widget.setObjectName("contentArea")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(0)

        # Page stack
        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack)

        main_layout.addWidget(content_widget, 1)

    def _register_pages(self):
        """Register page classes for lazy loading — no instantiation yet."""
        from app.ui.pages.dashboard_page import DashboardPage
        from app.ui.pages.maintenance_page import MaintenancePage
        from app.ui.pages.windows_tools_page import WindowsToolsPage
        from app.ui.pages.startup_page import StartupPage
        from app.ui.pages.about_page import AboutPage
        from app.ui.pages.activity_log_page import ActivityLogPage
        from app.ui.pages.settings_page import SettingsPage

        self._page_classes = {
            "dashboard": DashboardPage,
            "maintenance": MaintenancePage,
            "tools": WindowsToolsPage,
            "startup": StartupPage,
            "about": AboutPage,
            "activity_log": ActivityLogPage,
            "settings": SettingsPage,
        }

    def _get_or_create_page(self, page_id: str):
        """Return cached page or instantiate it for the first time."""
        if page_id not in self._pages:
            cls = self._page_classes.get(page_id)
            if cls is None:
                return None
            page = cls(self)
            self.stack.addWidget(page)
            self._pages[page_id] = page
        return self._pages[page_id]

    def _show_page(self, page_id: str):
        """Switch to the specified page with navigation generation guard."""
        if page_id == self._current_page_id:
            return

        # Notify previous page that it is being hidden
        prev_page = self._pages.get(self._current_page_id)
        if prev_page is not None and hasattr(prev_page, 'on_hide'):
            try:
                prev_page.on_hide()
            except Exception:
                pass

        page = self._get_or_create_page(page_id)
        if page is None:
            return

        self._nav_generation += 1
        gen = self._nav_generation
        self._current_page_id = page_id
        self.stack.setCurrentWidget(page)

        # Defer on_show only if user hasn't navigated away before the timer fires
        if hasattr(page, 'on_show'):
            def _safe_on_show():
                if self._nav_generation == gen and self._current_page_id == page_id:
                    page.on_show()
            QTimer.singleShot(50, _safe_on_show)

    def navigate_to(self, page_id: str):
        """Public method to navigate to a page."""
        self.sidebar.set_active(page_id)
        self._show_page(page_id)

    def _on_sidebar_theme_toggle(self, theme: str):
        """Handle theme toggle from sidebar buttons."""
        self.set_theme(theme)

    def _apply_theme(self, theme: str):
        """Apply theme stylesheet to the entire application."""
        stylesheet = ThemeEngine.get_stylesheet(theme)
        QApplication.instance().setStyleSheet(stylesheet)
        self.sidebar.update_theme(theme)

    def set_theme(self, theme: str):
        """Change the application theme."""
        self.settings.theme = theme
        self._apply_theme(theme)

    def closeEvent(self, event):
        """Handle window close."""
        event.accept()
