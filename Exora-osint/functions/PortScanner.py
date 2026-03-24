import socket
import threading
import json
import time
import subprocess
import platform
from concurrent.futures import ThreadPoolExecutor, as_completed

class PortScanner:
    
    def __init__(self):
        self.timeout = 2
        self.common_ports = {
            21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP",
            53: "DNS", 80: "HTTP", 110: "POP3", 143: "IMAP",
            443: "HTTPS", 445: "SMB", 3306: "MySQL", 3389: "RDP",
            5432: "PostgreSQL", 5900: "VNC", 8080: "HTTP Alt",
            8443: "HTTPS Alt", 27017: "MongoDB", 6379: "Redis",
            9200: "Elasticsearch", 5000: "Flask"
        }
    
    def check_port(self, host, port):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def get_ports(self):
        print("\n" + "="*70)
        print("📊 ПОПУЛЯРНЫЕ ПОРТЫ И СЕРВИСЫ")
        print("="*70 + "\n")
        
        for port, service in sorted(self.common_ports.items()):
            print(f"  {port:5} - {service:20} {'🟢' if port < 256 else '🔵'}")
        
        print("\n" + "="*70 + "\n")
        return self.common_ports
    
    def scan_ports(self, host, ports=None):
        if ports is None:
            ports = list(self.common_ports.keys())
        
        print(f"\n🔍 Сканирование хоста: {host}")
        print(f"📊 Портов для проверки: {len(ports)}\n")
        
        open_ports = {}
        
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((host, 80))
            sock.close()
            
            if result != 0 and result != 111 and result != 61:
                print(f"⚠️  Хост может быть недоступен\n")
        except:
            print(f"⚠️  Ошибка при проверке доступности хоста\n")
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(self.check_port, host, port): port for port in ports}
            
            completed = 0
            for future in as_completed(futures):
                port = futures[future]
                completed += 1
                
                try:
                    if future.result():
                        service = self.common_ports.get(port, "Unknown")
                        open_ports[port] = service
                        print(f"  ✅ Порт {port:5} открыт ({service})")
                except:
                    pass
                
                if completed % 5 == 0:
                    print(f"     [{completed}/{len(ports)}]", end='\r')
        
        print(f"\n\n" + "="*70)
        print(f"📊 РЕЗУЛЬТАТЫ: Найдено открытых портов: {len(open_ports)}")
        print("="*70)
        
        if open_ports:
            print("\n🟢 ОТКРЫТЫЕ ПОРТЫ:")
            for port in sorted(open_ports.keys()):
                print(f"  • {port:5} - {open_ports[port]}")
        else:
            print("\n❌ Открытых портов не найдено")
        
        print("\n" + "="*70 + "\n")
        return open_ports
    
    def scan_range(self, host, start_port=1, end_port=1000):
        print(f"\n🔍 Сканирование диапазона: {host}:{start_port}-{end_port}\n")
        
        ports = list(range(start_port, end_port + 1))
        open_ports = {}
        
        with ThreadPoolExecutor(max_workers=15) as executor:
            futures = {executor.submit(self.check_port, host, port): port for port in ports}
            
            for i, future in enumerate(as_completed(futures)):
                port = futures[future]
                
                try:
                    if future.result():
                        service = self.common_ports.get(port, "Unknown")
                        open_ports[port] = service
                        print(f"  ✅ Порт {port} открыт ({service})")
                except:
                    pass
                
                if (i + 1) % 50 == 0:
                    print(f"     [{i + 1}/{len(ports)}]", end='\r')
        
        print(f"\n\n" + "="*70)
        print(f"📊 РЕЗУЛЬТАТЫ: Найдено открытых портов: {len(open_ports)}")
        print("="*70)
        
        if open_ports:
            print("\n🟢 ОТКРЫТЫЕ ПОРТЫ:")
            for port in sorted(open_ports.keys()):
                print(f"  • {port} - {open_ports[port]}")
        else:
            print("\n❌ Открытых портов не найдено")
        
        print("\n" + "="*70 + "\n")
        return open_ports
    
    def get_hostname(self, ip):
        try:
            hostname = socket.gethostbyaddr(ip)[0]
            print(f"\n🌐 Имя хоста: {hostname}\n")
            return hostname
        except:
            print(f"\n❌ Не удалось получить имя хоста для {ip}\n")
            return None
    
    def get_ip_from_hostname(self, hostname):
        try:
            ip = socket.gethostbyname(hostname)
            print(f"\n📍 IP адрес: {ip}\n")
            return ip
        except:
            print(f"\n❌ Не удалось получить IP для {hostname}\n")
            return None


def run():
    scanner = PortScanner()
    
    while True:
        print("\n" + "="*70)
        print("🔌 СКАНИРОВАНИЕ ПОРТОВ")
        print("="*70)
        print("\nВыберите опцию:")
        print("  [1] 📊 Показать популярные порты")
        print("  [2] 🔍 Быстрое сканирование (популярные порты)")
        print("  [3] 📈 Полное сканирование (1-1000)")
        print("  [4] 🎯 Сканирование конкретного диапазона")
        print("  [5] 🌐 Получить имя хоста по IP")
        print("  [6] 📍 Получить IP по имени хоста")
        print("  [0] ❌ Выход")
        
        choice = input("\nВыбор (0-6): ").strip()
        
        if choice == '0':
            print("\n👋 До свидания!\n")
            break
        
        elif choice == '1':
            scanner.get_ports()
            input("Нажмите Enter для продолжения...")
        
        elif choice == '2':
            host = input("\n📍 Введите IP адрес или хост: ").strip()
            if host:
                scanner.scan_ports(host)
            input("Нажмите Enter для продолжения...")
        
        elif choice == '3':
            host = input("\n📍 Введите IP адрес или хост: ").strip()
            if host:
                print("\n⏳ Это может занять время...\n")
                scanner.scan_range(host, 1, 1000)
            input("Нажмите Enter для продолжения...")
        
        elif choice == '4':
            host = input("\n📍 Введите IP адрес или хост: ").strip()
            start = input("📊 Начальный порт (по умолчанию 1): ").strip()
            end = input("📊 Конечный порт (по умолчанию 65535): ").strip()
            
            try:
                start_port = int(start) if start else 1
                end_port = int(end) if end else 65535
                
                if 1 <= start_port <= end_port <= 65535:
                    scanner.scan_range(host, start_port, end_port)
                else:
                    print("❌ Некорректный диапазон портов")
            except ValueError:
                print("❌ Неверный ввод")
            
            input("Нажмите Enter для продолжения...")
        
        elif choice == '5':
            ip = input("\n📍 Введите IP адрес: ").strip()
            if ip:
                scanner.get_hostname(ip)
            input("Нажмите Enter для продолжения...")
        
        elif choice == '6':
            hostname = input("\n🌐 Введите имя хоста: ").strip()
            if hostname:
                scanner.get_ip_from_hostname(hostname)
            input("Нажмите Enter для продолжения...")
        
        else:
            print("\n❌ Неверный выбор")


if __name__ == '__main__':
    run()
