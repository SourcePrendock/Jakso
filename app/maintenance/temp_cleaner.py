"""
JAKSO - Temporary Files and Safe Cache Cleaner
Scans and cleans temporary files, safe caches, and junk without touching personal files,
browser sessions, cookies, passwords, or critical Windows audit logs.
"""

import os
import glob
from app.utils.helpers import format_bytes, expand_env_path


class TempCleaner:
    """Manages discovery and safe deletion of temporary files and caches."""

    CATEGORIES = {
        "user_temp": {
            "name": "Archivos Temporales de Usuario",
            "description": "Archivos temporales generados por aplicaciones en la sesión actual (%TEMP%)",
            "paths": ["%TEMP%"],
            "patterns": ["*"],
            "default": True
        },
        "windows_temp": {
            "name": "Temporales del Sistema Windows",
            "description": "Archivos temporales globales de Windows (%WINDIR%\\Temp)",
            "paths": ["%WINDIR%\\Temp"],
            "patterns": ["*"],
            "default": True
        },
        "local_app_temp": {
            "name": "Caché Temporal de LocalAppData",
            "description": "Archivos residuales en LocalAppData\\Temp y CrashDumps",
            "paths": [
                "%LOCALAPPDATA%\\Temp",
                "%LOCALAPPDATA%\\CrashDumps"
            ],
            "patterns": ["*"],
            "default": True
        },
        "thumb_cache": {
            "name": "Caché de Miniaturas de Explorador",
            "description": "Miniaturas generadas por el Explorador de Windows (.db y .tmp)",
            "paths": ["%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer"],
            "patterns": ["thumbcache_*.db", "iconcache_*.db"],
            "default": False
        },
        "update_cache": {
            "name": "Caché de Descargas de Windows Update",
            "description": "Instaladores temporales ya descargados por Windows Update",
            "paths": ["%WINDIR%\\SoftwareDistribution\\Download"],
            "patterns": ["*"],
            "default": True
        },
        "delivery_optimization": {
            "name": "Archivos de Optimización de Distribución",
            "description": "Caché residual de optimización de entrega de Windows",
            "paths": ["%WINDIR%\\SoftwareDistribution\\DeliveryOptimization"],
            "patterns": ["*"],
            "default": False
        },
        "inet_cache": {
            "name": "Caché de Red de Windows (INetCache)",
            "description": "Archivos temporales del motor de red de Windows",
            "paths": ["%LOCALAPPDATA%\\Microsoft\\Windows\\INetCache"],
            "patterns": ["*"],
            "default": True
        },
        "error_reporting": {
            "name": "Informes de Errores de Windows (WER)",
            "description": "Colas de reportes de fallos archivados",
            "paths": [
                "%LOCALAPPDATA%\\Microsoft\\Windows\\WER\\ReportArchive",
                "%LOCALAPPDATA%\\Microsoft\\Windows\\WER\\ReportQueue",
                "%PROGRAMDATA%\\Microsoft\\Windows\\WER\\ReportArchive",
                "%PROGRAMDATA%\\Microsoft\\Windows\\WER\\ReportQueue"
            ],
            "patterns": ["*"],
            "default": True
        }
    }

    @classmethod
    def scan_category(cls, cat_id: str) -> dict:
        """Scan a single category and return file count and total size."""
        cat = cls.CATEGORIES.get(cat_id)
        if not cat:
            return {"file_count": 0, "size_bytes": 0, "size_str": "0 B"}

        count = 0
        total_size = 0

        for raw_path in cat["paths"]:
            target_dir = expand_env_path(raw_path)
            if not os.path.exists(target_dir):
                continue

            for pattern in cat["patterns"]:
                if pattern == "*":
                    # Walk directory tree
                    try:
                        for root, _, files in os.walk(target_dir):
                            for f in files:
                                fpath = os.path.join(root, f)
                                try:
                                    sz = os.path.getsize(fpath)
                                    total_size += sz
                                    count += 1
                                except (OSError, PermissionError):
                                    continue
                    except (OSError, PermissionError):
                        continue
                else:
                    search_glob = os.path.join(target_dir, pattern)
                    for fpath in glob.glob(search_glob):
                        try:
                            if os.path.isfile(fpath):
                                total_size += os.path.getsize(fpath)
                                count += 1
                        except (OSError, PermissionError):
                            continue

        return {
            "category_id": cat_id,
            "name": cat["name"],
            "description": cat["description"],
            "file_count": count,
            "size_bytes": total_size,
            "size_str": format_bytes(total_size)
        }

    @classmethod
    def scan_all(cls) -> dict:
        """Scan all categories and return full report."""
        results = {}
        total_bytes = 0
        total_files = 0

        for cat_id in cls.CATEGORIES:
            res = cls.scan_category(cat_id)
            results[cat_id] = res
            total_bytes += res["size_bytes"]
            total_files += res["file_count"]

        return {
            "categories": results,
            "total_files": total_files,
            "total_bytes": total_bytes,
            "total_size_str": format_bytes(total_bytes)
        }

    @classmethod
    def clean_category(cls, cat_id: str) -> dict:
        """Clean files in a single category safely."""
        cat = cls.CATEGORIES.get(cat_id)
        if not cat:
            return {"files_deleted": 0, "bytes_freed": 0, "freed_str": "0 B"}

        deleted = 0
        bytes_freed = 0
        skipped = 0

        for raw_path in cat["paths"]:
            target_dir = expand_env_path(raw_path)
            if not os.path.exists(target_dir):
                continue

            for pattern in cat["patterns"]:
                if pattern == "*":
                    for root, dirs, files in os.walk(target_dir, topdown=False):
                        for f in files:
                            fpath = os.path.join(root, f)
                            try:
                                sz = os.path.getsize(fpath)
                                os.remove(fpath)
                                deleted += 1
                                bytes_freed += sz
                            except (PermissionError, OSError):
                                # File is in use or locked by another process
                                skipped += 1
                                continue
                        for d in dirs:
                            dpath = os.path.join(root, d)
                            try:
                                os.rmdir(dpath)
                            except (PermissionError, OSError):
                                pass
                else:
                    search_glob = os.path.join(target_dir, pattern)
                    for fpath in glob.glob(search_glob):
                        try:
                            if os.path.isfile(fpath):
                                sz = os.path.getsize(fpath)
                                os.remove(fpath)
                                deleted += 1
                                bytes_freed += sz
                        except (PermissionError, OSError):
                            skipped += 1
                            continue

        return {
            "category_id": cat_id,
            "files_deleted": deleted,
            "bytes_freed": bytes_freed,
            "freed_str": format_bytes(bytes_freed),
            "files_skipped": skipped
        }

    @classmethod
    def clean_selected(cls, category_ids: list[str]) -> dict:
        """Clean all specified categories."""
        total_deleted = 0
        total_bytes = 0
        total_skipped = 0
        category_reports = []

        for cid in category_ids:
            rep = cls.clean_category(cid)
            category_reports.append(rep)
            total_deleted += rep["files_deleted"]
            total_bytes += rep["bytes_freed"]
            total_skipped += rep["files_skipped"]

        return {
            "total_files_deleted": total_deleted,
            "total_bytes_freed": total_bytes,
            "total_freed_str": format_bytes(total_bytes),
            "total_skipped": total_skipped,
            "categories": category_reports
        }

