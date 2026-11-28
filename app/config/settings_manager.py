"""
JAKSO - Settings Manager (JSON-based persistence)
"""

import json
import os
import copy
from app.config.constants import DEFAULT_SETTINGS, APP_NAME


class SettingsManager:
    """Manages application settings with JSON persistence."""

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

        self._settings = copy.deepcopy(DEFAULT_SETTINGS)
        self._config_dir = self._get_config_dir()
        self._config_file = os.path.join(self._config_dir, "settings.json")
        self._load()

    def _get_config_dir(self) -> str:
        """Get persistent writable configuration directory in %LOCALAPPDATA%\Jakso."""
        local_appdata = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.expanduser("~")
        config_dir = os.path.join(local_appdata, APP_NAME)
        os.makedirs(config_dir, exist_ok=True)
        return config_dir

    def _load(self):
        """Load settings from file."""
        try:
            if os.path.exists(self._config_file):
                with open(self._config_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                # Merge with defaults (add new keys, keep saved values)
                for key, value in DEFAULT_SETTINGS.items():
                    if key not in saved:
                        saved[key] = value
                self._settings = saved
        except (json.JSONDecodeError, IOError, OSError):
            self._settings = copy.deepcopy(DEFAULT_SETTINGS)

    def save(self):
        """Save settings to file."""
        try:
            os.makedirs(self._config_dir, exist_ok=True)
            with open(self._config_file, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=2, ensure_ascii=False)
        except (IOError, OSError) as e:
            print(f"Error saving settings: {e}")

    def get(self, key: str, default=None):
        """Get a setting value."""
        return self._settings.get(key, default)

    def set(self, key: str, value):
        """Set a setting value and save."""
        self._settings[key] = value
        self.save()

    def reset(self):
        """Reset all settings to defaults."""
        self._settings = copy.deepcopy(DEFAULT_SETTINGS)
        self.save()

    @property
    def config_dir(self) -> str:
        return self._config_dir

    @property
    def theme(self) -> str:
        return self.get("theme", "dark")

    @theme.setter
    def theme(self, value: str):
        self.set("theme", value)

