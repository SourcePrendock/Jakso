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

def get_resource_path(relative_path: str) -> str:
    """Get absolute path to resource, compatible with PyInstaller --onefile (sys._MEIPASS)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


# Ensure working directory and sys.path
BASE_DIR = sys._MEIPASS if (getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")) else os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QCoreApplication
from PySide6.QtGui import QIcon

from app.config.constants import APP_FULL_NAME, APP_VERSION
from app.config.settings_manager import SettingsManager
from app.ui.main_window import MainWindow



def _get_crash_log_path() -> str:
    """Return persistent writable path for jakso_crash.log in %LOCALAPPDATA%\Jakso."""
    local_app_data = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    log_dir = os.path.join(local_app_data, "Jakso")
    try:
        os.makedirs(log_dir, exist_ok=True)
        return os.path.join(log_dir, "jakso_crash.log")
    except OSError:
        return os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "jakso_crash.log")


def _handle_unhandled_exception(exc_type, exc_value, exc_tb, thread_name: str = "MainThread"):
    """Log unhandled exceptions to jakso_crash.log and show an error dialog."""
    import traceback
    from datetime import datetime
    from PySide6.QtWidgets import QApplication, QMessageBox

    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return

    if exc_tb is not None:
        tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    else:
        tb_text = (
            f"{exc_type.__name__}: {exc_value}\n"
            "Stack (exc_tb was None):\n" + "".join(traceback.format_stack())
        )
    log_path = _get_crash_log_path()
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n{'=' * 70}\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write(f"Thread: {thread_name}\n")
            f.write(tb_text)
    except OSError:
        pass

    msg = (
        f"Se produjo un error inesperado en {thread_name}:\n\n"
        f"{exc_type.__name__}: {exc_value}\n\n"
        f"El detalle completo se guardó en:\n{log_path}"
    )
    try:
        ctypes.windll.user32.MessageBoxW(0, msg, "Error Crítico - Jakso", 0x10)
    except Exception:
        pass


def _install_crash_handlers():
    """Install global exception hooks for main thread and background threads."""
    import threading
    sys.excepthook = lambda t, v, tb: _handle_unhandled_exception(t, v, tb, "MainThread")
    if hasattr(threading, "excepthook"):
        threading.excepthook = lambda args: _handle_unhandled_exception(
            args.exc_type, args.exc_value, args.exc_traceback,
            getattr(args.thread, "name", "BackgroundThread")
        )


def main():
    # Enable high-DPI scaling
    QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QCoreApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    _install_crash_handlers()
    app = QApplication(sys.argv)
    app.setApplicationName("Jakso")
    app.setApplicationDisplayName(APP_FULL_NAME)
    app.setApplicationVersion(APP_VERSION)

    # Set application icon
    ico_path = get_resource_path(os.path.join("assets", "logo", "jakso.ico"))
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

