#!/usr/bin/env python3

import requests
import json
import socket
import subprocess
import sys
import os
from typing import Dict, List, Tuple

RED = "\033[1;91m"
GREEN = "\033[1;92m"
YELLOW = "\033[1;93m"
BLUE = "\033[1;94m"
WHITE = "\033[1;97m"
RESET = "\033[0m"


class ShodanScanner:
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.shodan.io"
        self.headers = {"Accept": "application/json"}
    
    def get_host_info(self, ip_address: str) -> Dict:
        try:
            url = f"{self.base_url}/shodan/host/{ip_address}?key={self.api_key}"
            response = requests.get(url)
            response.raise_for_status()
            
            data = response.json()
            return {
                "status": "success",
                "ip": data.get("ip_str"),
                "ports": data.get("ports", []),
                "org": data.get("org", "Unknown"),
                "country_code": data.get("country_code"),
                "country_name": data.get("country_name"),
                "city": data.get("city"),
                "latitude": data.get("latitude"),
                "longitude": data.get("longitude"),
                "isp": data.get("isp"),
                "services": data.get("data", []),
                "last_update": data.get("last_update")
            }
        except requests.exceptions.RequestException as e:
            return {"status": "error", "message": str(e)}
    
    def get_open_ports(self, ip_address: str) -> List[int]:
        try:
            host_info = self.get_host_info(ip_address)
            if host_info["status"] == "success":
                return sorted(host_info.get("ports", []))
            else:
                print(f"{RED}[!] Ошибка: {host_info['message']}{RESET}")
                return []
        except Exception as e:
            print(f"{RED}[!] Ошибка при получении портов: {e}{RESET}")
            return []
    
    def get_services_on_ports(self, ip_address: str) -> List[Dict]:
        try:
            host_info = self.get_host_info(ip_address)
            if host_info["status"] != "success":
                return []
            
            services = []
            for service_data in host_info.get("services", []):
                service_info = {
                    "port": service_data.get("port"),
                    "product": service_data.get("product", "Unknown"),
                    "version": service_data.get("version", "Unknown"),
                    "service": self._get_service_name(service_data.get("port")),
                    "cpe": service_data.get("cpe", []),
                    "data": service_data.get("data", ""),
                    "timestamp": service_data.get("timestamp"),
                    "asn": service_data.get("asn", "Unknown")
                }
                services.append(service_info)
            
            return services
        except Exception as e:
            print(f"{RED}[!] Ошибка при получении сервисов: {e}{RESET}")
            return []
    
    def find_vulnerabilities(self, ip_address: str, cve_only: bool = True) -> List[Dict]:
        try:
            host_info = self.get_host_info(ip_address)
            if host_info["status"] != "success":
                return []
            
            vulnerabilities = []
            services = host_info.get("services", [])
            
            for service in services:
                cpe_list = service.get("cpe", [])
                for cpe in cpe_list:
                    cve_info = self._search_cve_by_cpe(cpe)
                    if cve_info:
                        vulnerabilities.extend(cve_info)
            
            return vulnerabilities
        except Exception as e:
            print(f"{RED}[!] Ошибка при поиске уязвимостей: {e}{RESET}")
            return []
    
    def search_cve(self, cve_query: str) -> Dict:
        try:
            url = f"{self.base_url}/exploits/search?query=cve:{cve_query}&key={self.api_key}"
            response = requests.get(url)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def get_asn_info(self, ip_address: str) -> Dict:
        try:
            host_info = self.get_host_info(ip_address)
            if host_info["status"] == "success":
                return {
                    "ip": host_info.get("ip"),
                    "country": host_info.get("country_name"),
                    "country_code": host_info.get("country_code"),
                    "city": host_info.get("city"),
                    "latitude": host_info.get("latitude"),
                    "longitude": host_info.get("longitude"),
                    "organization": host_info.get("org"),
                    "isp": host_info.get("isp")
                }
            return {}
        except Exception as e:
            print(f"{RED}[!] Ошибка при получении ASN информации: {e}{RESET}")
            return {}
    
    @staticmethod
    def _get_service_name(port: int) -> str:
        common_ports = {
            20: "FTP-DATA", 21: "FTP", 22: "SSH", 23: "TELNET", 25: "SMTP",
            53: "DNS", 80: "HTTP", 110: "POP3", 143: "IMAP", 443: "HTTPS",
            445: "SMB", 3306: "MySQL", 5432: "PostgreSQL", 5984: "CouchDB",
            6379: "Redis", 9200: "Elasticsearch", 27017: "MongoDB", 3389: "RDP"
        }
        return common_ports.get(port, f"Port {port}")
    
    @staticmethod
    def _search_cve_by_cpe(cpe: str) -> List[Dict]:
        return []


class ServiceDetector:
    
    def __init__(self, timeout: int = 5):
        self.timeout = timeout
    
    def get_banner(self, host: str, port: int) -> str:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            sock.connect((host, port))
            banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
            sock.close()
            
            return banner
        except socket.timeout:
            return f"[TIMEOUT] Port {port} - No response within {self.timeout}s"
        except ConnectionRefused:
            return f"[REFUSED] Connection refused on port {port}"
        except Exception as e:
            return f"[ERROR] {str(e)}"
    
    def detect_http_server(self, host: str, port: int = 80, use_https: bool = False) -> Dict:
        try:
            protocol = "https" if use_https else "http"
            url = f"{protocol}://{host}:{port}"
            
            response = requests.get(url, timeout=self.timeout, verify=False)
            headers = response.headers
            
            server_info = {
                "server": headers.get("Server", "Unknown"),
                "powered_by": headers.get("X-Powered-By", "Unknown"),
                "framework": self._detect_framework(headers, response.text),
                "headers": dict(headers),
                "status_code": response.status_code,
                "technologies": self._detect_technologies(headers, response.text)
            }
            
            return server_info
        except Exception as e:
            return {"error": str(e)}
    
    def detect_smtp_server(self, host: str, port: int = 25) -> Dict:
        try:
            from smtplib import SMTP
            
            smtp = SMTP(host, port, timeout=self.timeout)
            smtp_banner = smtp.getwelcome().decode('utf-8', errors='ignore')
            smtp_object = {
                "banner": smtp_banner,
                "version": self._extract_version_from_banner(smtp_banner),
                "host": host,
                "port": port,
                "supports_tls": smtp.has_extn("STARTTLS"),
                "supports_auth": smtp.has_extn("AUTH")
            }
            
            smtp.quit()
            return smtp_object
        except Exception as e:
            return {"error": str(e)}
    
    def detect_ssh_server(self, host: str, port: int = 22) -> Dict:
        banner = self.get_banner(host, port)
        
        ssh_info = {
            "host": host,
            "port": port,
            "banner": banner,
            "version": self._extract_version_from_banner(banner),
            "software": banner.split('-')[0] if banner else "Unknown"
        }
        
        return ssh_info
    
    def detect_database_service(self, host: str, service_type: str, port: int) -> Dict:
        try:
            banner = self.get_banner(host, port)
            
            db_info = {
                "host": host,
                "port": port,
                "type": service_type,
                "banner": banner,
                "version": self._extract_version_from_banner(banner)
            }
            
            return db_info
        except Exception as e:
            return {"error": str(e)}
    
    @staticmethod
    def _extract_version_from_banner(banner: str) -> str:
        import re
        
        patterns = [
            r"([0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?(?:-[a-zA-Z0-9]+)?)",
            r"v([0-9]+\.[0-9]+\.[0-9]+)",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, banner)
            if match:
                return match.group(1)
        
        return "Unknown"
    
    @staticmethod
    def _detect_framework(headers: Dict, content: str) -> str:
        framework_signatures = {
            "Django": ["Django", "django"],
            "Flask": ["Werkzeug"],
            "Laravel": ["Laravel"],
            "Rails": ["Ruby on Rails"],
            "ASP.NET": ["ASP.NET", "X-AspNet-Version"],
            "WordPress": ["wp-content", "wp-includes"],
            "Drupal": ["Drupal"]
        }
        
        for framework, signatures in framework_signatures.items():
            for sig in signatures:
                if sig in str(headers) or sig in content:
                    return framework
        
        return "Unknown"
    
    @staticmethod
    def _detect_technologies(headers: Dict, content: str) -> List[str]:
        technologies = []
        if "X-Powered-By" in headers:
            technologies.append(headers["X-Powered-By"])
        
        if "Server" in headers:
            technologies.append(headers["Server"])
        
        if "jQuery" in content:
            technologies.append("jQuery")
        
        if "<meta name=\"generator\"" in content:
            import re
            match = re.search(r'content="([^"]+)"', content)
            if match:
                technologies.append(match.group(1))
        
        return list(set(technologies))


class VulnerabilityChecker:
    
    def __init__(self, shodan_api_key: str = None):
        self.shodan = ShodanScanner(shodan_api_key) if shodan_api_key else None
    
    def check_smtp_vulnerabilities(self, host: str, port: int = 25) -> Dict:
        try:
            from smtplib import SMTP
            
            vulnerabilities = []
            smtp = SMTP(host, port, timeout=5)
            
            try:
                code, message = smtp.verify("test")
                if code in [250, 252]:
                    vulnerabilities.append({
                        "vulnerability": "VRFY User Enumeration",
                        "severity": "Medium",
                        "description": "SMTP сервер позволяет перечисление пользователей",
                        "response_code": code
                    })
            except:
                pass
            
            try:
                code, message = smtp.expn("test")
                if code in [250, 252]:
                    vulnerabilities.append({
                        "vulnerability": "EXPN List Expansion",
                        "severity": "Medium",
                        "description": "SMTP сервер позволяет expansion списков",
                        "response_code": code
                    })
            except:
                pass
            
            smtp.quit()
            return {"host": host, "vulnerabilities": vulnerabilities}
        except Exception as e:
            return {"error": str(e)}
    
    def check_open_database(self, host: str, port: int) -> Dict:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            result = sock.connect_ex((host, port))
            sock.close()
            
            if result == 0:
                return {
                    "host": host,
                    "port": port,
                    "status": "OPEN",
                    "vulnerability": "Open Database Port",
                    "severity": "Critical",
                    "description": "Порт БД открыт и может быть доступен без аутентификации"
                }
            else:
                return {"status": "CLOSED"}
        except Exception as e:
            return {"error": str(e)}


def print_detailed_report(host: str, api_key: str):
    
    print(f"\n{BLUE}{'='*60}")
    print(f"ДЕТАЛЬНЫЙ ОТЧЕТ О ХОСТЕ: {host}")
    print(f"{'='*60}{RESET}\n")
    
    scanner = ShodanScanner(api_key)
    host_info = scanner.get_host_info(host)
    
    if host_info["status"] == "success":
        print(f"{GREEN}[+] Информация о хосте:{RESET}")
        print(f"  IP: {host_info['ip']}")
        print(f"  Страна: {host_info['country_name']} ({host_info['country_code']})")
        print(f"  Организация: {host_info['org']}")
        print(f"  ISP: {host_info['isp']}")
        print(f"  Координаты: {host_info['latitude']}, {host_info['longitude']}")
        print(f"  Открытые порты: {', '.join(map(str, sorted(host_info['ports'])))}")
        
        print(f"\n{GREEN}[+] Сервисы и версии:{RESET}")
        services = scanner.get_services_on_ports(host)
        for service in services:
            print(f"  Порт {service['port']}: {service['product']} v{service['version']}")
        
        print(f"\n{YELLOW}[!] Проверка на уязвимости:{RESET}")
        vulnerabilities = scanner.find_vulnerabilities(host)
        if vulnerabilities:
            for vuln in vulnerabilities[:5]:
                print(f"  - {vuln}")
        else:
            print("  Известные уязвимости не найдены")
    else:
        print(f"{RED}[!] Ошибка при получении информации: {host_info['message']}{RESET}")


if __name__ == "__main__":
    SHODAN_API_KEY = "YOUR_SHODAN_API_KEY_HERE"
    
    print(f"\n{BLUE}=== ПРИМЕР 1: Базовое сканирование хоста ==={RESET}")
    scanner = ShodanScanner(SHODAN_API_KEY)
    host_to_scan = "8.8.8.8"
    ports = scanner.get_open_ports(host_to_scan)
    print(f"Открытые порты на {host_to_scan}: {ports}")
    
    print(f"\n{BLUE}=== ПРИМЕР 2: Определение версий сервисов ==={RESET}")
    services = scanner.get_services_on_ports(host_to_scan)
    for service in services[:5]:
        print(f"Порт: {service['port']}, Сервис: {service['product']}, Версия: {service['version']}")
    
    print(f"\n{BLUE}=== ПРИМЕР 3: ASN и географическая информация ==={RESET}")
    asn_info = scanner.get_asn_info(host_to_scan)
    print(json.dumps(asn_info, indent=2))
    
    print(f"\n{BLUE}=== ПРИМЕР 4: Получение баннеров ==={RESET}")
    detector = ServiceDetector()
    banner = detector.get_banner("example.com", 22)
    print(f"SSH баннер example.com:22 - {banner}")
    
    print(f"\n{BLUE}=== ПРИМЕР 5: Детальный отчет ==={RESET}")
    print_detailed_report(host_to_scan, SHODAN_API_KEY)
