"""
JAKSO - Automated Functional and Unit Tests
Verifies that all core modules, system queries, and UI components initialize without errors.
"""

import unittest
import sys
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.hardware.hardware_info import HardwareInfo
from app.licensing.license_detector import LicenseDetector
from app.network.connectivity import NetworkDiagnostics
from app.network.dns_tools import flush_dns
from app.network.adapter_manager import AdapterManager
from app.services.fast_startup import FastStartup
from app.maintenance.temp_cleaner import TempCleaner
from app.maintenance.recycle_bin import RecycleBinManager
from app.maintenance.pc_boost import PcBoost
from app.core.process_manager import ProcessManager
from app.core.startup_manager import StartupManager
from app.config.settings_manager import SettingsManager
from app.config.constants import THEME_DARK, THEME_LIGHT
from app.themes.theme_engine import ThemeEngine


class TestJaksoSuite(unittest.TestCase):

    def test_settings_manager(self):
        sm = SettingsManager()
        self.assertIsNotNone(sm.config_dir)
        sm.set("test_key", "test_val")
        self.assertEqual(sm.get("test_key"), "test_val")

    def test_theme_engine(self):
        dark_css = ThemeEngine.get_stylesheet(THEME_DARK)
        self.assertTrue(len(dark_css) > 100)
        self.assertIn("QMainWindow", dark_css)

        light_css = ThemeEngine.get_stylesheet(THEME_LIGHT)
        self.assertTrue(len(light_css) > 100)
        self.assertIn("QMainWindow", light_css)

    def test_hardware_cpu(self):
        cpu = HardwareInfo.get_cpu_info()
        self.assertIn("name", cpu)
        self.assertIn("cores", cpu)
        self.assertIn("threads", cpu)
        self.assertGreater(cpu["cores"], 0)
        print(f"[TEST] CPU: {cpu['name']} ({cpu['cores']}C / {cpu['threads']}T)")

    def test_hardware_ram(self):
        ram = HardwareInfo.get_ram_info()
        self.assertIn("total_gb", ram)
        self.assertGreater(ram["total_gb"], 0)
        print(f"[TEST] RAM: {ram['total_gb']} GB total, {ram['available_gb']} GB available")

    def test_hardware_mac(self):
        macs = HardwareInfo.get_mac_addresses()
        self.assertIn("ethernet_mac", macs)
        self.assertIn("wifi_mac", macs)
        print(f"[TEST] Physical MACs - Ethernet: {macs['ethernet_mac']}, Wi-Fi: {macs['wifi_mac']}")

    def test_license_detector(self):
        lic = LicenseDetector.detect()
        self.assertIn("edition", lic)
        self.assertIn("activation_status", lic)
        self.assertIn("license_type", lic)
        self.assertIn(lic["license_type"], ["OEM", "RETAIL", "VOLUME: KMS", "MAK", "VOLUME", "SIN LICENCIA / NO ACTIVADO", "DESCONOCIDO"])
        print(f"[TEST] Windows License: {lic['edition']} | Tipo: {lic['license_type']} | Estado: {lic['activation_status']}")

    def test_fast_startup_status(self):
        status = FastStartup.get_status()
        self.assertIn(status, ["ACTIVADO", "DESACTIVADO", "DESCONOCIDO"])
        print(f"[TEST] Fast Startup Status: {status}")

    def test_recycle_bin_query(self):
        info = RecycleBinManager.get_info()
        self.assertIn("item_count", info)
        self.assertIn("size_bytes", info)
        print(f"[TEST] Recycle Bin: {info['item_count']} items, {info['size_str']}")

    def test_temp_cleaner_scan(self):
        scan = TempCleaner.scan_all()
        self.assertIn("total_bytes", scan)
        self.assertIn("categories", scan)
        print(f"[TEST] Temp Cleaner: {scan['total_files']} files, {scan['total_size_str']} recoverable")

    def test_process_manager(self):
        procs = ProcessManager.get_processes(sort_by="memory")
        self.assertGreater(len(procs), 0)
        first = procs[0]
        self.assertIn("pid", first)
        self.assertIn("name", first)
        self.assertIn("memory_str", first)
        print(f"[TEST] Process Manager loaded {len(procs)} processes. Top process: {first['name']} ({first['memory_str']})")

    def test_startup_manager(self):
        items = StartupManager.get_startup_items()
        self.assertIsInstance(items, list)
        print(f"[TEST] Startup Manager found {len(items)} startup entries.")

    def test_pc_boost(self):
        boost = PcBoost.boost()
        self.assertIn("ram_before_percent", boost)
        self.assertIn("ram_after_percent", boost)
        self.assertIn("processes_optimized", boost)
        print(f"[TEST] PC Boost: RAM {boost['ram_before_percent']}% -> {boost['ram_after_percent']}%. Process trimmed: {boost['processes_optimized']}")


if __name__ == "__main__":
    unittest.main()

