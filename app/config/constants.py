"""
JAKSO - Application Constants
"""

APP_NAME = "Jakso"
APP_FULL_NAME = "Jakso Windows Maintenance Suite"
APP_VERSION = "1.0.0"
APP_AUTHOR = "Jakso"
APP_DESCRIPTION = "Professional Windows maintenance and optimization suite"

# Theme identifiers
THEME_DARK = "dark"
THEME_LIGHT = "light"

# Color palette
class Colors:
    # Primary purple palette
    PRIMARY = "#7B2FBE"
    PRIMARY_LIGHT = "#9B59B6"
    PRIMARY_DARK = "#5B1F9E"
    PRIMARY_HOVER = "#8E44C9"
    PRIMARY_PRESSED = "#6A2AAD"
    ACCENT = "#A855F7"
    ACCENT_SOFT = "#C084FC"

    # Dark theme
    DARK_BG = "#0F0F1A"
    DARK_BG_SECONDARY = "#161625"
    DARK_SURFACE = "#1E1E32"
    DARK_CARD = "#252540"
    DARK_CARD_HOVER = "#2D2D50"
    DARK_BORDER = "#35355A"
    DARK_TEXT = "#F0F0F5"
    DARK_TEXT_SECONDARY = "#A0A0B8"
    DARK_TEXT_MUTED = "#6B6B85"
    DARK_SIDEBAR = "#131322"
    DARK_SIDEBAR_HOVER = "#1E1E35"
    DARK_SIDEBAR_ACTIVE = "#252545"

    # Light theme
    LIGHT_BG = "#F4F4F8"
    LIGHT_BG_SECONDARY = "#EBEBF0"
    LIGHT_SURFACE = "#FFFFFF"
    LIGHT_CARD = "#FFFFFF"
    LIGHT_CARD_HOVER = "#F8F8FC"
    LIGHT_BORDER = "#E0E0E8"
    LIGHT_TEXT = "#1A1A2E"
    LIGHT_TEXT_SECONDARY = "#5A5A72"
    LIGHT_TEXT_MUTED = "#9090A5"
    LIGHT_SIDEBAR = "#FFFFFF"
    LIGHT_SIDEBAR_HOVER = "#F0F0F5"
    LIGHT_SIDEBAR_ACTIVE = "#F0EAFF"

    # Status colors
    SUCCESS = "#22C55E"
    WARNING = "#F59E0B"
    ERROR = "#EF4444"
    INFO = "#3B82F6"

# Navigation items (Clean 7 items, without redundant deep_clean)
NAV_ITEMS = [
    {"id": "dashboard", "label": "Inicio", "icon": "dashboard"},
    {"id": "maintenance", "label": "Mantenimiento", "icon": "maintenance"},
    {"id": "tools", "label": "Herramientas", "icon": "tools"},
    {"id": "startup", "label": "Inicio de Windows", "icon": "startup"},
    {"id": "about", "label": "Acerca de", "icon": "about"},
    {"id": "activity_log", "label": "Historial", "icon": "history"},
    {"id": "settings", "label": "Configuración", "icon": "settings"},
]

# Settings defaults
DEFAULT_SETTINGS = {
    "theme": THEME_DARK,
    "start_minimized": False,
    "start_with_windows": False,
    "notifications_enabled": True,
    "language": "es",
    "first_run": True,
}

# Protected Windows processes that should not be killed
PROTECTED_PROCESSES = {
    "System", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe",
    "services.exe", "lsass.exe", "svchost.exe", "dwm.exe", "explorer.exe",
    "spoolsv.exe", "System Idle Process", "Registry", "fontdrvhost.exe",
    "conhost.exe", "RuntimeBroker.exe", "taskhostw.exe", "sihost.exe",
    "ctfmon.exe", "SecurityHealthSystray.exe", "SecurityHealthService.exe",
    "MsMpEng.exe", "NisSrv.exe", "WmiPrvSE.exe", "dllhost.exe",
    "SearchIndexer.exe", "wuauserv.exe",
}

# Temp directories to clean (relative to environment variables)
TEMP_DIRS = [
    ("%TEMP%", "User Temp"),
    ("%WINDIR%\\Temp", "Windows Temp"),
    ("%LOCALAPPDATA%\\Temp", "Local App Temp"),
]

# Safe cache directories
SAFE_CACHE_DIRS = [
    ("%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer\\thumbcache_*.db", "Thumbnail Cache"),
    ("%LOCALAPPDATA%\\Microsoft\\Windows\\INetCache", "IE Cache"),
    ("%WINDIR%\\Prefetch", "Prefetch (requires admin)"),
    ("%WINDIR%\\SoftwareDistribution\\Download", "Windows Update Cache"),
]
