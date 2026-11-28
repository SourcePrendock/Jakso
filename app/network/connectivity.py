"""
JAKSO - Network Connectivity and Diagnostics
Probes gateway, DNS servers, DNS resolution, ping connectivity, IPv4/IPv6, and active adapters.
Safely handles Windows encoding (cp1252/latin-1) without decoding crashes.
"""

import subprocess
import socket
import re
import json


class NetworkDiagnostics:
    """Diagnoses network connectivity parameters."""

    @classmethod
    def test_ping(cls, host: str = "8.8.8.8", count: int = 2) -> dict:
        """Pings a target host and returns status and latency."""
        cmd = f"ping -n {count} -w 1500 {host}"
        try:
            res = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            output = res.stdout.decode("cp1252", errors="replace")
            if "TTL=" in output or "bytes=" in output or "tiempo=" in output or "time=" in output:
                avg_match = re.search(r'(Average|Media) = (\d+)ms', output)
                latency = f"{avg_match.group(2)} ms" if avg_match else "OK"
                return {"reachable": True, "latency": latency, "host": host}
            return {"reachable": False, "latency": "Sin respuesta", "host": host}
        except Exception as e:
            return {"reachable": False, "latency": str(e), "host": host}

    @classmethod
    def test_dns_resolution(cls, domain: str = "google.com") -> dict:
        """Tests DNS resolution using socket.gethostbyname."""
        try:
            ip = socket.gethostbyname(domain)
            return {"resolved": True, "ip": ip, "domain": domain}
        except Exception as e:
            return {"resolved": False, "ip": "Error", "domain": domain, "error": str(e)}

    @classmethod
    def _clean_ip_string(cls, raw: str) -> str:
        """Extract clean IPv4 address from raw string or object representation."""
        if not raw:
            return "No Disponible"
        # Match standard IPv4
        match = re.search(r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b', str(raw))
        if match:
            return match.group(0)
        return str(raw).strip()

    @classmethod
    def get_network_details(cls) -> dict:
        """Gathers full network configuration via ipconfig and PowerShell."""
        details = {
            "ipv4": "No Disponible",
            "ipv6": "No Disponible",
            "gateway": "No Disponible",
            "dns_servers": [],
            "active_adapters": [],
            "internet_access": False,
            "dns_resolution_ok": False,
            "latency": "—"
        }

        # Run quick connectivity check
        ping_res = cls.test_ping("8.8.8.8", 1)
        details["internet_access"] = ping_res["reachable"]
        details["latency"] = ping_res["latency"]

        # Run DNS check
        dns_res = cls.test_dns_resolution("google.com")
        details["dns_resolution_ok"] = dns_res["resolved"]

        # Query active config via PowerShell Get-NetIPConfiguration
        ps_cmd = "Get-NetIPConfiguration -ErrorAction SilentlyContinue | Select-Object InterfaceAlias, IPv4Address, IPv6Address, IPv4DefaultGateway, DNSServer | ConvertTo-Json -Depth 3 -Compress"
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
                capture_output=True,
                timeout=12,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            raw_json = res.stdout.decode("utf-8", errors="replace").strip()
            if res.returncode == 0 and raw_json and raw_json != "null":
                data = json.loads(raw_json)
                configs = [data] if isinstance(data, dict) else data
                for c in configs:
                    # Gateway - extract clean IP, avoiding raw PowerShell object representation
                    gw = c.get("IPv4DefaultGateway")
                    if gw and details["gateway"] == "No Disponible":
                        if isinstance(gw, dict):
                            raw_gw = gw.get("NextHop") or gw.get("IPAddress") or str(gw)
                        elif isinstance(gw, list) and len(gw) > 0:
                            first_gw = gw[0]
                            raw_gw = first_gw.get("NextHop") if isinstance(first_gw, dict) else str(first_gw)
                        else:
                            raw_gw = str(gw)
                        clean_gw = cls._clean_ip_string(raw_gw)
                        if clean_gw != "No Disponible" and not clean_gw.startswith("0.0.0.0"):
                            details["gateway"] = clean_gw

                    # IPv4
                    ip4 = c.get("IPv4Address")
                    if ip4 and details["ipv4"] == "No Disponible":
                        if isinstance(ip4, dict) and ip4.get("IPAddress"):
                            details["ipv4"] = cls._clean_ip_string(ip4["IPAddress"])
                        elif isinstance(ip4, list) and len(ip4) > 0:
                            first = ip4[0]
                            val = first.get("IPAddress") if isinstance(first, dict) else first
                            details["ipv4"] = cls._clean_ip_string(val)
                        elif isinstance(ip4, str):
                            details["ipv4"] = cls._clean_ip_string(ip4)

                    # IPv6
                    ip6 = c.get("IPv6Address")
                    if ip6 and details["ipv6"] == "No Disponible":
                        if isinstance(ip6, dict) and ip6.get("IPAddress"):
                            details["ipv6"] = str(ip6["IPAddress"])
                        elif isinstance(ip6, list) and len(ip6) > 0:
                            first = ip6[0]
                            details["ipv6"] = str(first.get("IPAddress") if isinstance(first, dict) else first)

                    # DNS Servers
                    dns = c.get("DNSServer")
                    if dns:
                        dns_list = [dns] if isinstance(dns, dict) else dns
                        for d in dns_list:
                            addresses = d.get("ServerAddresses") if isinstance(d, dict) else None
                            if addresses:
                                if isinstance(addresses, list):
                                    for a in addresses:
                                        clean_a = cls._clean_ip_string(a)
                                        if clean_a not in details["dns_servers"]:
                                            details["dns_servers"].append(clean_a)
                                else:
                                    clean_a = cls._clean_ip_string(addresses)
                                    if clean_a not in details["dns_servers"]:
                                        details["dns_servers"].append(clean_a)
        except Exception:
            pass

        # Fallback to ipconfig if gateway or IPv4 still missing
        if details["gateway"] == "No Disponible" or details["ipv4"] == "No Disponible":
            try:
                res = subprocess.run(
                    "ipconfig",
                    shell=True,
                    capture_output=True,
                    timeout=8,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                output = res.stdout.decode("cp1252", errors="replace")
                for line in output.splitlines():
                    if "Puerta de enlace predeterminada" in line or "Default Gateway" in line:
                        clean_gw = cls._clean_ip_string(line)
                        if clean_gw != "No Disponible" and details["gateway"] == "No Disponible":
                            details["gateway"] = clean_gw
                    elif "Dirección IPv4" in line or "IPv4 Address" in line:
                        clean_ip = cls._clean_ip_string(line)
                        if clean_ip != "No Disponible" and details["ipv4"] == "No Disponible":
                            details["ipv4"] = clean_ip
            except Exception:
                pass

        return details
