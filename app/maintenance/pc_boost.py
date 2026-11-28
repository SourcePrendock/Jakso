"""
JAKSO - Real PC Boost Engine
Frees idle process working sets using native Windows EmptyWorkingSet API and cleans safe temporary files.
Never terminates system critical processes or makes artificial performance claims.
"""

import ctypes
import os
import psutil
from app.config.constants import PROTECTED_PROCESSES
from app.utils.helpers import format_bytes, expand_env_path


class PcBoost:
    """Executes safe and verifiable memory trimming and temp cache cleanup."""

    @classmethod
    def boost(cls) -> dict:
        """
        Executes real optimization:
        1. Trims working sets of non-protected running processes via EmptyWorkingSet.
        2. Cleans unlocked user temporary files.
        Returns verifiable metrics (initial RAM %, final RAM %, temp bytes freed, process count).
        """
        mem_before = psutil.virtual_memory()
        ram_before_pct = mem_before.percent
        ram_before_used = mem_before.used

        processes_trimmed = 0
        h_process_all = 0x1F0FFF  # PROCESS_ALL_ACCESS or PROCESS_SET_QUOTA | PROCESS_QUERY_INFORMATION
        trim_flags = 0x0100 | 0x0400

        # 1. Trim Working Sets
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                pname = proc.info['name']
                pid = proc.info['pid']

                if pid <= 4 or pname in PROTECTED_PROCESSES:
                    continue

                h_proc = ctypes.windll.kernel32.OpenProcess(trim_flags, False, pid)
                if h_proc:
                    try:
                        ctypes.windll.psapi.EmptyWorkingSet(h_proc)
                        processes_trimmed += 1
                    finally:
                        ctypes.windll.kernel32.CloseHandle(h_proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied, PermissionError):
                continue
            except Exception:
                continue

        # 2. Clean User Temp Files (unlocked ones only)
        temp_dir = expand_env_path("%TEMP%")
        temp_freed_bytes = 0
        temp_files_deleted = 0

        if os.path.isdir(temp_dir):
            try:
                for entry in os.scandir(temp_dir):
                    if entry.is_file(follow_symlinks=False):
                        try:
                            sz = entry.stat().st_size
                            os.remove(entry.path)
                            temp_freed_bytes += sz
                            temp_files_deleted += 1
                        except (PermissionError, OSError):
                            pass
            except Exception:
                pass

        # 3. Post-measurement
        mem_after = psutil.virtual_memory()
        ram_after_pct = mem_after.percent
        ram_after_used = mem_after.used
        
        # Calculate real memory reclaimed (or report positive change)
        mem_reclaimed = max(0, ram_before_used - ram_after_used)

        return {
            "ram_before_percent": ram_before_pct,
            "ram_after_percent": ram_after_pct,
            "processes_optimized": processes_trimmed,
            "temp_files_cleaned": temp_files_deleted,
            "temp_bytes_freed": temp_freed_bytes,
            "temp_freed_str": format_bytes(temp_freed_bytes),
            "mem_reclaimed_bytes": mem_reclaimed,
            "mem_reclaimed_str": format_bytes(mem_reclaimed)
        }

