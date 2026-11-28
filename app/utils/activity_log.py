"""
JAKSO - Activity Log
"""

import os
import json
from datetime import datetime
from app.config.settings_manager import SettingsManager


class ActivityLog:
    """Records all operations performed by Jakso."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        settings = SettingsManager()
        self._log_dir = os.path.join(settings.config_dir, "logs")
        os.makedirs(self._log_dir, exist_ok=True)
        self._log_file = os.path.join(self._log_dir, "activity.json")
        self._entries = []
        self._load()

    def _load(self):
        """Load existing log entries."""
        try:
            if os.path.exists(self._log_file):
                with open(self._log_file, "r", encoding="utf-8") as f:
                    self._entries = json.load(f)
        except (json.JSONDecodeError, IOError):
            self._entries = []

    def _save(self):
        """Save log entries to file."""
        try:
            # Keep only last 1000 entries
            if len(self._entries) > 1000:
                self._entries = self._entries[-1000:]
            with open(self._log_file, "w", encoding="utf-8") as f:
                json.dump(self._entries, f, indent=2, ensure_ascii=False)
        except (IOError, OSError):
            pass

    def log(self, operation: str, result: str = "OK", detail: str = "",
            duration: float = 0, error: str = ""):
        """Log an operation."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "operation": operation,
            "result": result,
            "detail": detail,
            "duration_seconds": round(duration, 2),
            "error": error,
        }
        self._entries.append(entry)
        self._save()

    def get_entries(self, limit: int = 100) -> list:
        """Get recent log entries."""
        return list(reversed(self._entries[-limit:]))

    def get_all_entries(self) -> list:
        """Get all log entries."""
        return list(reversed(self._entries))

    def clear(self):
        """Clear all log entries."""
        self._entries = []
        self._save()

    def export_txt(self, filepath: str) -> bool:
        """Export log to TXT file."""
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write("=" * 70 + "\n")
                f.write("JAKSO - Historial de Actividad\n")
                f.write(f"Exportado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 70 + "\n\n")

                for entry in reversed(self._entries):
                    f.write(f"Fecha: {entry['timestamp']}\n")
                    f.write(f"Operación: {entry['operation']}\n")
                    f.write(f"Resultado: {entry['result']}\n")
                    if entry.get('detail'):
                        f.write(f"Detalle: {entry['detail']}\n")
                    if entry.get('duration_seconds'):
                        f.write(f"Duración: {entry['duration_seconds']}s\n")
                    if entry.get('error'):
                        f.write(f"Error: {entry['error']}\n")
                    f.write("-" * 40 + "\n")

            return True
        except (IOError, OSError):
            return False

    @property
    def entry_count(self) -> int:
        return len(self._entries)

