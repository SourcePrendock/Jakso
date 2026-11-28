"""
JAKSO - Windows Maintenance Suite
Main entry point for the application.
"""

import sys
import os
import ctypes

# Set Windows Application User Model ID for taskbar grouping and icon display
try:
    myappid = "jakso.maintenance.suite.1.0"
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except Exception:
    pass

# Ensure working directory and sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QCoreApplication
from PySide6.QtGui import QIcon

from app.config.constants import APP_FULL_NAME, APP_VERSION
from app.config.settings_manager import SettingsManager
from app.ui.main_window import MainWindow


def main():
    # Enable high-DPI scaling
    QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QCoreApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("Jakso")
    app.setApplicationDisplayName(APP_FULL_NAME)
    app.setApplicationVersion(APP_VERSION)

    # Set application icon
    ico_path = os.path.join(BASE_DIR, "assets", "logo", "jakso.ico")
    if os.path.exists(ico_path):
        app.setWindowIcon(QIcon(ico_path))

    # Initialize main window
    window = MainWindow()

    # Check if started minimized
    settings = SettingsManager()
    if "--minimized" in sys.argv or settings.get("start_minimized", False):
        window.showMinimized()
    else:
        window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

