"""
JAKSO - Hardware and System Information Module
Queries real hardware information via psutil, WMI / CIM PowerShell queries, and native APIs.
"""

import os
import platform
import subprocess
import json
import psutil
from app.utils.helpers import format_bytes


class HardwareInfo:
    """Retrieves detailed and accurate hardware/system information."""

    _cached_cpu = None
    _cached_system = None
    _cached_gpu = None
    _cached_macs = None

    @staticmethod
    def _run_ps_json(cmd: str, timeout: int = 25):
        """Helper to run a PowerShell command and parse JSON output."""
        full_cmd = f"powershell -NoProfile -ExecutionPolicy Bypass -Command \"{cmd} | ConvertTo-Json -Depth 3 -Compress\""
        try:
            res = subprocess.run(
                full_cmd,
                shell=True,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            raw_txt = res.stdout.decode("utf-8", errors="replace").strip()
            if res.returncode == 0 and raw_txt:
                return json.loads(raw_txt)
        except Exception:
            pass
        return None

    @classmethod
    def get_cpu_info(cls, force_refresh: bool = False) -> dict:
        """Get CPU specifications."""
        if cls._cached_cpu is not None and not force_refresh:
            # Just refresh current usage
            cached = dict(cls._cached_cpu)
            cached["usage_percent"] = psutil.cpu_percent(interval=None)
            return cached
        info = {
            "name": platform.processor() or "No Disponible",
            "manufacturer": "No Disponible",
            "cores": psutil.cpu_count(logical=False) or 0,
            "threads": psutil.cpu_count(logical=True) or 0,
            "current_freq_ghz": 0.0,
            "usage_percent": psutil.cpu_percent(interval=0.1)
        }

        # Query Win32_Processor for exact name & manufacturer
        ps_cmd = "Get-CimInstance Win32_Processor | Select-Object -First 1 Name, Manufacturer, MaxClockSpeed, NumberOfCores, NumberOfLogicalProcessors"
        data = cls._run_ps_json(ps_cmd)
        if isinstance(data, dict):
            if data.get("Name"):
                info["name"] = str(data["Name"]).strip()
            if data.get("Manufacturer"):
                info["manufacturer"] = str(data["Manufacturer"]).strip()
            if data.get("NumberOfCores"):
                info["cores"] = int(data["NumberOfCores"])
            if data.get("NumberOfLogicalProcessors"):
                info["threads"] = int(data["NumberOfLogicalProcessors"])
            if data.get("MaxClockSpeed"):
                info["current_freq_ghz"] = round(float(data["MaxClockSpeed"]) / 1000.0, 2)

        try:
            freq = psutil.cpu_freq()
            if freq and freq.current:
                info["current_freq_ghz"] = round(freq.current / 1000.0, 2)
        except Exception:
            pass

        return info

    @classmethod
    def get_ram_info(cls) -> dict:
        """Get RAM capacity, usage, speed and type."""
        mem = psutil.virtual_memory()
        info = {
            "total_bytes": mem.total,
            "total_gb": round(mem.total / (1024 ** 3), 2),
            "available_gb": round(mem.available / (1024 ** 3), 2),
            "used_gb": round(mem.used / (1024 ** 3), 2),
            "usage_percent": mem.percent,
            "speed_mhz": "No Disponible",
            "type": "No Disponible",
            "slots_used": 0
        }

        ps_cmd = "Get-CimInstance Win32_PhysicalMemory | Select-Object Speed, ConfiguredClockSpeed, MemoryType, SMBIOSMemoryType"
        data = cls._run_ps_json(ps_cmd)
        if data:
            modules = [data] if isinstance(data, dict) else data
            info["slots_used"] = len(modules)
            speeds = []
            types = []
            
            # SMBIOSMemoryType codes: 24: DDR3, 26: DDR4, 34: DDR5, 30: LPDDR4, 35: LPDDR5
            type_map = {
                20: "DDR", 21: "DDR2", 24: "DDR3", 26: "DDR4",
                29: "LPDDR3", 30: "LPDDR4", 34: "DDR5", 35: "LPDDR5"
            }

            for m in modules:
                spd = m.get("ConfiguredClockSpeed") or m.get("Speed")
                if spd:
                    speeds.append(f"{spd} MHz")
                smb = m.get("SMBIOSMemoryType") or m.get("MemoryType")
                if smb in type_map:
                    types.append(type_map[smb])

            if speeds:
                info["speed_mhz"] = speeds[0]
            if types:
                info["type"] = types[0]

        return info

    @classmethod
    def get_storage_info(cls) -> list:
        """Get list of physical storage drives and partitions."""
        drives = []

        # Get logical partitions first
        partitions = psutil.disk_partitions(all=False)
        logical_map = {}
        for p in partitions:
            try:
                usage = psutil.disk_usage(p.mountpoint)
                logical_map[p.device.rstrip('\\')] = {
                    "mountpoint": p.mountpoint,
                    "fstype": p.fstype,
                    "total_gb": round(usage.total / (1024 ** 3), 2),
                    "used_gb": round(usage.used / (1024 ** 3), 2),
                    "free_gb": round(usage.free / (1024 ** 3), 2),
                    "percent": usage.percent
                }
            except Exception:
                continue

        # Query physical disks from CIM
        ps_cmd = "Get-CimInstance Win32_DiskDrive | Select-Object DeviceID, Model, Size, MediaType, InterfaceType"
        data = cls._run_ps_json(ps_cmd)
        
        # Also query Get-PhysicalDisk for SSD/HDD/NVMeMediaType
        disk_types = {}
        type_cmd = "Get-PhysicalDisk | Select-Object DeviceId, FriendlyName, MediaType, BusType"
        type_data = cls._run_ps_json(type_cmd)
        if type_data:
            type_list = [type_data] if isinstance(type_data, dict) else type_data
            for td in type_list:
                name = td.get("FriendlyName") or ""
                bus = td.get("BusType") or ""
                mtype = td.get("MediaType") or ""
                label = mtype
                if bus and bus.upper() == "NVME":
                    label = "NVMe SSD"
                elif mtype and mtype.upper() == "SSD":
                    label = "SSD"
                elif mtype and mtype.upper() == "HDD":
                    label = "HDD"
                if name:
                    disk_types[name.strip().lower()] = label

        if data:
            drive_list = [data] if isinstance(data, dict) else data
            for d in drive_list:
                model = str(d.get("Model") or "Disco Genérico").strip()
                size_bytes = int(d.get("Size") or 0)
                size_gb = round(size_bytes / (1024 ** 3), 2)
                
                # Determine disk type
                inferred_type = disk_types.get(model.lower(), "No Disponible")
                if inferred_type == "No Disponible":
                    if "nvme" in model.lower():
                        inferred_type = "NVMe SSD"
                    elif "ssd" in model.lower():
                        inferred_type = "SSD"
                    elif d.get("MediaType"):
                        inferred_type = str(d["MediaType"])

                drives.append({
                    "model": model,
                    "total_gb": size_gb,
                    "type": inferred_type,
                    "partitions": []
                })

        # Match with partitions or create entries directly from partitions
        if not drives:
            for dev, pinfo in logical_map.items():
                drives.append({
                    "model": f"Unidad {dev}",
                    "total_gb": pinfo["total_gb"],
                    "used_gb": pinfo["used_gb"],
                    "free_gb": pinfo["free_gb"],
                    "percent": pinfo["percent"],
                    "type": "No Disponible",
                    "mountpoint": pinfo["mountpoint"]
                })
        else:
            # Attach logical partitions info
            for drive in drives:
                drive["partitions"] = list(logical_map.values())
                # Calculate total / used / free
                if logical_map:
                    first = list(logical_map.values())[0]
                    drive["used_gb"] = first.get("used_gb", 0)
                    drive["free_gb"] = first.get("free_gb", 0)
                    drive["percent"] = first.get("percent", 0)

        return drives

    @classmethod
    def get_gpu_info(cls) -> list:
        """Get GPU controllers info."""
        gpus = []
        ps_cmd = "Get-CimInstance Win32_VideoController | Select-Object Name, AdapterCompatibility, DriverVersion, AdapterRAM"
        data = cls._run_ps_json(ps_cmd)
        if data:
            gpu_list = [data] if isinstance(data, dict) else data
            for g in gpu_list:
                name = str(g.get("Name") or "").strip()
                if not name:
                    continue
                manufacturer = str(g.get("AdapterCompatibility") or "No Disponible").strip()
                driver = str(g.get("DriverVersion") or "No Disponible").strip()
                
                vram_bytes = g.get("AdapterRAM") or 0
                vram_str = "No Disponible"
                if vram_bytes and int(vram_bytes) > 0:
                    vram_mb = round(int(vram_bytes) / (1024 ** 2))
                    if vram_mb >= 1024:
                        vram_str = f"{round(vram_mb / 1024, 1)} GB"
                    else:
                        vram_str = f"{vram_mb} MB"

                gpus.append({
                    "name": name,
                    "manufacturer": manufacturer,
                    "driver_version": driver,
                    "vram": vram_str
                })

        if not gpus:
            gpus.append({
                "name": "Adaptador de pantalla básico de Microsoft",
                "manufacturer": "Microsoft",
                "driver_version": "No Disponible",
                "vram": "No Disponible"
            })
        return gpus

    @classmethod
    def get_system_info(cls) -> dict:
        """Get PC manufacturer, model, serial number, device name and OS details."""
        info = {
            "manufacturer": "No Disponible",
            "model": "No Disponible",
            "serial_number": "No Disponible",
            "device_name": platform.node() or "No Disponible",
            "os_name": "Windows",
            "os_version": "No Disponible",
            "os_build": "No Disponible",
            "architecture": platform.machine() or "x64"
        }

        # Query Win32_ComputerSystem
        ps_cs = "Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer, Model, Name, SystemType"
        cs_data = cls._run_ps_json(ps_cs)
        if isinstance(cs_data, dict):
            if cs_data.get("Manufacturer"):
                mfg = str(cs_data["Manufacturer"]).strip()
                if mfg and mfg.lower() not in ["to be filled by o.e.m.", "system manufacturer"]:
                    info["manufacturer"] = mfg
            if cs_data.get("Model"):
                mdl = str(cs_data["Model"]).strip()
                if mdl and mdl.lower() not in ["to be filled by o.e.m.", "system product name"]:
                    info["model"] = mdl
            if cs_data.get("Name"):
                info["device_name"] = str(cs_data["Name"]).strip()

        # Query Win32_BIOS for serial number
        ps_bios = "Get-CimInstance Win32_BIOS | Select-Object SerialNumber"
        bios_data = cls._run_ps_json(ps_bios)
        if isinstance(bios_data, dict):
            serial = str(bios_data.get("SerialNumber") or "").strip()
            if serial and serial.lower() not in ["to be filled by o.e.m.", "default string", "none", "0"]:
                info["serial_number"] = serial

        # Query OS details
        ps_os = "Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture"
        os_data = cls._run_ps_json(ps_os)
        if isinstance(os_data, dict):
            if os_data.get("Caption"):
                info["os_name"] = str(os_data["Caption"]).strip()
            if os_data.get("Version"):
                info["os_version"] = str(os_data["Version"]).strip()
            if os_data.get("BuildNumber"):
                info["os_build"] = str(os_data["BuildNumber"]).strip()
            if os_data.get("OSArchitecture"):
                info["architecture"] = str(os_data["OSArchitecture"]).strip()

        return info

    @classmethod
    def get_mac_addresses(cls) -> dict:
        """
        Get MAC addresses EXCLUSIVELY for physical Ethernet and Wi-Fi adapters.
        Ignores virtual, VPN, Hyper-V, WSL, etc.
        Returns:
            {
                "ethernet_mac": "XX:XX:XX:XX:XX:XX" or "Sin Mac",
                "wifi_mac": "XX:XX:XX:XX:XX:XX" or "Sin Mac"
            }
        """
        macs = {
            "ethernet_mac": "Sin Mac",
            "wifi_mac": "Sin Mac"
        }

        # Query NetAdapter via PowerShell which accurately exposes physical adapters and interface types
        ps_cmd = "Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Select-Object Name, InterfaceDescription, MacAddress, MediaType, PhysicalMediaType, Status"
        data = cls._run_ps_json(ps_cmd)
        if data:
            adapters = [data] if isinstance(data, dict) else data
            for a in adapters:
                mac = str(a.get("MacAddress") or "").strip().upper()
                if not mac or mac in ["00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF"]:
                    continue

                desc = str(a.get("InterfaceDescription") or "").lower()
                name = str(a.get("Name") or "").lower()
                media = str(a.get("PhysicalMediaType") or a.get("MediaType") or "").lower()

                # Filter out virtual/vpn/hyper-v if they slipped past -Physical
                virtual_keywords = ["virtual", "vpn", "hyper-v", "vmware", "virtualbox", "tap-", "wsl", "loopback", "bluetooth"]
                if any(kw in desc or kw in name for kw in virtual_keywords):
                    continue

                is_wifi = "wi-fi" in desc or "wi-fi" in name or "wireless" in desc or "802.11" in desc or "802.11" in media or "wlan" in desc or "wireless" in media
                is_ethernet = "ethernet" in desc or "ethernet" in name or "gigabit" in desc or "realtek pcie" in desc or "intel(r) ethernet" in desc or "lan" in desc or "802.3" in media

                if is_wifi and macs["wifi_mac"] == "Sin Mac":
                    macs["wifi_mac"] = mac
                elif is_ethernet and macs["ethernet_mac"] == "Sin Mac":
                    macs["ethernet_mac"] = mac

        # Fallback to Win32_NetworkAdapter if Get-NetAdapter returned empty
        if macs["ethernet_mac"] == "Sin Mac" and macs["wifi_mac"] == "Sin Mac":
            ps_fallback = "Get-CimInstance Win32_NetworkAdapter -Filter 'PhysicalAdapter=True' | Select-Object Name, MACAddress, AdapterType"
            fb_data = cls._run_ps_json(ps_fallback)
            if fb_data:
                fb_list = [fb_data] if isinstance(fb_data, dict) else fb_data
                for a in fb_list:
                    mac = str(a.get("MACAddress") or "").strip().upper()
                    name = str(a.get("Name") or "").lower()
                    if not mac:
                        continue
                    if any(kw in name for kw in ["virtual", "vpn", "hyper-v", "vmware", "virtualbox", "tap", "bluetooth"]):
                        continue
                    if "wi-fi" in name or "wireless" in name:
                        if macs["wifi_mac"] == "Sin Mac":
                            macs["wifi_mac"] = mac
                    else:
                        if macs["ethernet_mac"] == "Sin Mac":
                            macs["ethernet_mac"] = mac

        return macs

    @classmethod
    def get_hardware_temperature(cls) -> str:
        """Attempt to read CPU temperature via WMI/CIM MSAcpi_ThermalZoneTemperature."""
        ps_cmd = "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue | Select-Object CurrentTemperature"
        data = cls._run_ps_json(ps_cmd, timeout=5)
        if data:
            items = [data] if isinstance(data, dict) else data
            for item in items:
                raw_k = item.get("CurrentTemperature")
                if raw_k:
                    # Raw temperature is in tenths of Kelvin: (raw - 2732) / 10
                    celsius = round((float(raw_k) - 2732) / 10.0, 1)
                    if 0 < celsius < 120:
                        return f"{celsius} °C"
        return "No Disponible"

    @classmethod
    def get_uptime_str(cls) -> str:
        """Get system uptime string in format 'Xd Yh Zm'."""
        try:
            import datetime
            boot = datetime.datetime.fromtimestamp(psutil.boot_time())
            delta = datetime.datetime.now() - boot
            days = delta.days
            hours = delta.seconds // 3600
            mins = (delta.seconds % 3600) // 60
            if days > 0:
                return f"{days}d {hours}h {mins}m"
            return f"{hours}h {mins}m"
        except Exception:
            return "—"

    @classmethod
    def get_gpu_telemetry(cls) -> dict:
        """
        Get real-time GPU utilization and temperature.
        Tries nvidia-smi first (fast, <15ms), with graceful fallback.
        """
        try:
            res = subprocess.run(
                "nvidia-smi --query-gpu=utilization.gpu,temperature.gpu --format=csv,noheader,nounits",
                shell=True,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=2,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode == 0:
                out = res.stdout.decode("utf-8", errors="replace").strip()
                if out:
                    parts = [p.strip() for p in out.split(",")]
                    if len(parts) >= 2:
                        return {
                            "util_percent": float(parts[0]),
                            "temp_c": float(parts[1]),
                            "temp_str": f"{parts[1]} °C",
                            "available": True
                        }
        except Exception:
            pass
        return {
            "util_percent": 0.0,
            "temp_c": None,
            "temp_str": "—",
            "available": False
        }

    @classmethod
    def get_health_score(cls, cpu_pct: float, ram_pct: float, disk_pct: float = 0.0) -> dict:
        """
        Calculates a dynamic system health score out of 100 based on resource strain.
        """
        penalty = 0.0
        # CPU penalty: if CPU > 50%
        if cpu_pct > 50:
            penalty += (cpu_pct - 50) * 0.4
        # RAM penalty: if RAM > 70%
        if ram_pct > 70:
            penalty += (ram_pct - 70) * 0.5
        # Disk penalty: if Disk > 85%
        if disk_pct > 85:
            penalty += (disk_pct - 85) * 0.6

        score = max(50, min(100, int(round(100.0 - penalty))))
        if score >= 90:
            label = "Excelente"
            status = "success"
        elif score >= 75:
            label = "Bueno"
            status = "info"
        elif score >= 60:
            label = "Aceptable"
            status = "warning"
        else:
            label = "Atención"
            status = "error"

        return {
            "score": score,
            "score_str": f"{score}/100",
            "label": label,
            "status": status
        }
