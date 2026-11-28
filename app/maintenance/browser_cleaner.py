"""
JAKSO - Browser Cache and Session Cleaner
Safely cleans cache, cookies and history from Chrome, Brave, Edge, Opera, Opera GX and Firefox.
Never deletes saved passwords, extensions, or personal sync data.
"""

import os
import glob
import subprocess
from app.utils.helpers import format_bytes

_LOCAL = os.environ.get("LOCALAPPDATA", "")
_APPDATA = os.environ.get("APPDATA", "")

BROWSER_PROFILES = {
    "chrome": {
        "name": "Google Chrome", "icon": "🌐", "process": "chrome.exe",
        "paths": [os.path.join(_LOCAL, "Google", "Chrome", "User Data")],
        "cache_subdirs": ["Cache", "Cache2", "Code Cache", "GPUCache"],
        "cookies_subdirs": ["Cookies", "Cookies-journal"],
        "history_files": ["History", "History-journal", "Top Sites", "Top Sites-journal"],
    },
    "brave": {
        "name": "Brave Browser", "icon": "🦁", "process": "brave.exe",
        "paths": [os.path.join(_LOCAL, "BraveSoftware", "Brave-Browser", "User Data")],
        "cache_subdirs": ["Cache", "Cache2", "Code Cache", "GPUCache"],
        "cookies_subdirs": ["Cookies", "Cookies-journal"],
        "history_files": ["History", "History-journal", "Top Sites"],
    },
    "edge": {
        "name": "Microsoft Edge", "icon": "🔷", "process": "msedge.exe",
        "paths": [os.path.join(_LOCAL, "Microsoft", "Edge", "User Data")],
        "cache_subdirs": ["Cache", "Cache2", "Code Cache", "GPUCache"],
        "cookies_subdirs": ["Cookies", "Cookies-journal"],
        "history_files": ["History", "History-journal", "Top Sites"],
    },
    "opera": {
        "name": "Opera", "icon": "🔴", "process": "opera.exe",
        "paths": [os.path.join(_APPDATA, "Opera Software", "Opera Stable")],
        "cache_subdirs": ["Cache", "Cache2", "Code Cache", "GPUCache"],
        "cookies_subdirs": ["Cookies", "Cookies-journal"],
        "history_files": ["History", "History-journal"],
        "chromium_flat": True,
    },
    "opera_gx": {
        "name": "Opera GX", "icon": "🎮", "process": "opera.exe",
        "paths": [os.path.join(_APPDATA, "Opera Software", "Opera GX Stable")],
        "cache_subdirs": ["Cache", "Cache2", "Code Cache", "GPUCache"],
        "cookies_subdirs": ["Cookies", "Cookies-journal"],
        "history_files": ["History", "History-journal"],
        "chromium_flat": True,
    },
    "firefox": {
        "name": "Mozilla Firefox", "icon": "🦊", "process": "firefox.exe",
        "paths": [os.path.join(_APPDATA, "Mozilla", "Firefox", "Profiles")],
        "cache_subdirs": ["cache2", "startupCache", "shader-cache"],
        "cookies_subdirs": ["cookies.sqlite", "cookies.sqlite-journal"],
        "history_files": ["places.sqlite-journal", "formhistory.sqlite-journal"],
        "is_firefox": True,
    },
}


def _is_process_running(proc: str) -> bool:
    try:
        res = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {proc}", "/FO", "CSV", "/NH"],
            capture_output=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        return proc.lower() in res.stdout.decode("cp1252", errors="replace").lower()
    except Exception:
        return False


def _dir_size(path: str) -> int:
    total = 0
    try:
        for root, _, files in os.walk(path):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
    except OSError:
        pass
    return total


def _rm(path: str) -> tuple[int, int]:
    if not os.path.exists(path):
        return 0, 0
    if os.path.isfile(path):
        try:
            freed = os.path.getsize(path)
            os.remove(path)
            return freed, 1
        except OSError:
            return 0, 0
    freed = 0; deleted = 0
    for root, dirs, files in os.walk(path, topdown=False):
        for f in files:
            fp = os.path.join(root, f)
            try:
                freed += os.path.getsize(fp)
                os.remove(fp)
                deleted += 1
            except OSError:
                pass
        for d in dirs:
            try:
                os.rmdir(os.path.join(root, d))
            except OSError:
                pass
    return freed, deleted


def _chromium_profiles(base: str, flat: bool = False) -> list[str]:
    """Get list of Chromium profile dirs."""
    if flat:
        return [base] if os.path.isdir(base) else []
    profiles = []
    default = os.path.join(base, "Default")
    if os.path.isdir(default):
        profiles.append(default)
    for d in glob.glob(os.path.join(base, "Profile *")):
        if os.path.isdir(d):
            profiles.append(d)
    return profiles


class BrowserCleaner:
    """Detects and cleans browser cache/cookies/history."""

    @classmethod
    def detect_installed(cls) -> dict[str, dict]:
        installed = {}
        for bid, info in BROWSER_PROFILES.items():
            for path in info["paths"]:
                if info.get("is_firefox"):
                    if os.path.isdir(path) and glob.glob(os.path.join(path, "*.default*")):
                        installed[bid] = {**info, "detected_path": path}
                        break
                elif info.get("chromium_flat"):
                    if os.path.isdir(path):
                        installed[bid] = {**info, "detected_path": path}
                        break
                else:
                    if os.path.isdir(os.path.join(path, "Default")):
                        installed[bid] = {**info, "detected_path": path}
                        break
        return installed

    @classmethod
    def estimate_total_size(cls, browser_id: str) -> str:
        info = BROWSER_PROFILES.get(browser_id, {})
        total = 0
        for base in info.get("paths", []):
            if info.get("is_firefox"):
                for prof in glob.glob(os.path.join(base, "*.default*")):
                    for sub in info.get("cache_subdirs", []):
                        total += _dir_size(os.path.join(prof, sub))
            elif info.get("chromium_flat"):
                for sub in info.get("cache_subdirs", []):
                    total += _dir_size(os.path.join(base, sub))
            else:
                for prof in _chromium_profiles(base):
                    for sub in info.get("cache_subdirs", []):
                        total += _dir_size(os.path.join(prof, sub))
        return format_bytes(total)

    @classmethod
    def clean_browser(cls, browser_id: str, clean_cache: bool,
                      clean_cookies: bool, clean_history: bool) -> dict:
        """Clean browser data. Returns result dict."""
        info = BROWSER_PROFILES.get(browser_id)
        if not info:
            return {"success": False, "error": "Navegador no reconocido", "freed_str": "0 B"}

        process = info.get("process", "")
        if process and _is_process_running(process):
            return {
                "success": False,
                "error": f"{info['name']} esta abierto. Cierralo primero.",
                "freed_str": "0 B",
                "process_running": True
            }

        total_freed = 0
        total_deleted = 0

        def process_profile(prof: str):
            nonlocal total_freed, total_deleted
            if clean_cache:
                for sub in info.get("cache_subdirs", []):
                    f, d = _rm(os.path.join(prof, sub))
                    total_freed += f; total_deleted += d
            if clean_cookies:
                for fname in info.get("cookies_subdirs", []):
                    f, d = _rm(os.path.join(prof, fname))
                    total_freed += f; total_deleted += d
            if clean_history:
                for fname in info.get("history_files", []):
                    f, d = _rm(os.path.join(prof, fname))
                    total_freed += f; total_deleted += d

        for base in info.get("paths", []):
            if info.get("is_firefox"):
                for prof in glob.glob(os.path.join(base, "*.default*")):
                    process_profile(prof)
            elif info.get("chromium_flat"):
                process_profile(base)
            else:
                for prof in _chromium_profiles(base):
                    process_profile(prof)

        return {
            "success": True,
            "freed_bytes": total_freed,
            "freed_str": format_bytes(total_freed),
            "files_deleted": total_deleted,
        }
