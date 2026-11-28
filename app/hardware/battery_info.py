"""
JAKSO - Battery Diagnostic Module
Reads battery health, cycle count, capacity, and charge state via WMI.
Gracefully handles desktop systems with no battery.
"""

import subprocess
import json


class BatteryInfo:
    """Retrieves comprehensive battery information from WMI."""

    @staticmethod
    def _run_ps(cmd: str, timeout: int = 10) -> any:
        full = f"{cmd} | ConvertTo-Json -Depth 3 -Compress"
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", full],
                capture_output=True, timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            raw = res.stdout.decode("utf-8", errors="replace").strip()
            if raw and raw != "null":
                return json.loads(raw)
        except Exception:
            pass
        return None

    @classmethod
    def get_battery_data(cls) -> dict:
        """
        Returns complete battery info dict. Key 'has_battery' is False for desktops.
        """
        bat_data = cls._run_ps(
            "Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | "
            "Select-Object Name, BatteryStatus, EstimatedChargeRemaining, "
            "Chemistry, FullChargeCapacity, DesignCapacity, Voltage"
        )

        if not bat_data:
            return {
                "has_battery": False,
                "reason": "Equipo de escritorio detectado: No se encontro ninguna bateria instalada en el sistema"
            }

        item = bat_data if isinstance(bat_data, dict) else bat_data[0]
        charge_pct = item.get("EstimatedChargeRemaining") or 0
        status_code = item.get("BatteryStatus") or 0
        chemistry_code = item.get("Chemistry") or 0
        design_cap = item.get("DesignCapacity") or 0
        full_cap = item.get("FullChargeCapacity") or 0
        voltage_mv = item.get("Voltage") or 0

        status_map = {
            1: "Descargando", 2: "Corriente Alterna / Cargado",
            3: "Cargando completo", 4: "Bajo", 5: "Critico",
            6: "Cargando", 7: "Cargando (nivel alto)",
            8: "Cargando (nivel bajo)", 9: "Cargando (critico)",
            10: "Sin definir", 11: "Cargando parcialmente"
        }
        chemistry_map = {
            1: "Otro", 2: "Desconocido", 3: "Plomo-Acido",
            4: "Niquel-Cadmio (NiCd)", 5: "Niquel-Metal Hidruro (NiMH)",
            6: "Litio-Ion (Li-Ion)", 7: "Zinc-Aire", 8: "Litio-Polimero (LiPo)"
        }

        status_txt = status_map.get(status_code, f"Codigo {status_code}")
        chemistry_txt = chemistry_map.get(chemistry_code, "No disponible")
        is_charging = status_code in (3, 6, 7, 8, 9, 11)

        # Health calculation
        health_pct = None
        health_label = "No disponible"

        # Try advanced WMI namespaces for better data
        full_charge_wmi = None
        design_cap_wmi = None
        cycle_count = None

        try:
            fc_data = cls._run_ps(
                "Get-CimInstance -Namespace root\\wmi -ClassName BatteryFullChargedCapacity "
                "-ErrorAction SilentlyContinue | Select-Object FullChargedCapacity"
            )
            if fc_data:
                item_fc = fc_data if isinstance(fc_data, dict) else fc_data[0]
                full_charge_wmi = item_fc.get("FullChargedCapacity")
        except Exception:
            pass

        try:
            sd_data = cls._run_ps(
                "Get-CimInstance -Namespace root\\wmi -ClassName BatteryStaticData "
                "-ErrorAction SilentlyContinue | Select-Object DesignedCapacity"
            )
            if sd_data:
                item_sd = sd_data if isinstance(sd_data, dict) else sd_data[0]
                design_cap_wmi = item_sd.get("DesignedCapacity")
        except Exception:
            pass

        try:
            cc_data = cls._run_ps(
                "Get-CimInstance -Namespace root\\wmi -ClassName BatteryCycleCount "
                "-ErrorAction SilentlyContinue | Select-Object CycleCount"
            )
            if cc_data:
                item_cc = cc_data if isinstance(cc_data, dict) else cc_data[0]
                cycle_count = item_cc.get("CycleCount")
        except Exception:
            pass

        final_full = full_charge_wmi or full_cap
        final_design = design_cap_wmi or design_cap

        if final_design and final_full and final_design > 0:
            health_pct = round((final_full / final_design) * 100, 1)
            if health_pct >= 80:
                health_label = "Optima"
            elif health_pct >= 60:
                health_label = "Buena"
            elif health_pct >= 40:
                health_label = "Degradada"
            else:
                health_label = "Reemplazo recomendado"

        return {
            "has_battery": True,
            "name": str(item.get("Name") or "Bateria del sistema"),
            "charge_percent": charge_pct,
            "status": status_txt,
            "is_charging": is_charging,
            "chemistry": chemistry_txt,
            "health_percent": health_pct,
            "health_label": health_label,
            "design_capacity_mwh": final_design,
            "full_capacity_mwh": final_full,
            "cycle_count": cycle_count,
            "voltage_mv": voltage_mv,
        }
