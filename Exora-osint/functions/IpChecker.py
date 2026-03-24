import requests
import json
import socket
import re

def get_ip_info(ip_address):
    try:
        response = requests.get(f"http://ip-api.com/json/{ip_address}")
        data = response.json()
        
        if data['status'] == 'success':
            return data
        else:
            return None
    except:
        return None

def get_additional_info(ip_address):
    info = []
    
    try:
        hostname = socket.gethostbyaddr(ip_address)[0]
        info.append(f"Hostname: {hostname}")
    except:
        info.append("Hostname: Не найден")
    
    if ip_address.startswith(('192.168.', '10.', '172.')):
        info.append("Тип: Приватный IP (локальная сеть)")
    elif ip_address.startswith('127.'):
        info.append("Тип: Localhost")
    else:
        info.append("Тип: Публичный IP")
    
    return info

def create_google_maps_link(lat, lon):
    return f"https://www.google.com/maps?q={lat},{lon}"

def is_valid_ip(ip):
    pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if re.match(pattern, ip):
        parts = ip.split('.')
        return all(0 <= int(part) <= 255 for part in parts)
    return False

def run():
    while True:
        ip_address = input("Введите айпи ").strip()
        
        if ip_address.lower() == 'back':
            break
            
        if not is_valid_ip(ip_address):
            print("[!] Неверный формат IP-адреса")
            continue
            
        print(f"\n[+] Проверяю IP: {ip_address}")
        print("-" * 40)
        
        ip_info = get_ip_info(ip_address)
        
        if ip_info:
            print(f"🌍 Страна: {ip_info.get('country', 'Неизвестно')}")
            print(f"🏙️  Регион: {ip_info.get('regionName', 'Неизвестно')}")
            print(f"🏘️  Город: {ip_info.get('city', 'Неизвестно')}")
            print(f"📮 Почтовый индекс: {ip_info.get('zip', 'Неизвестно')}")
            print(f"📍 Широта: {ip_info.get('lat', 'Неизвестно')}")
            print(f"📍 Долгота: {ip_info.get('lon', 'Неизвестно')}")
            print(f"🏢 ISP: {ip_info.get('isp', 'Неизвестно')}")
            print(f"🏢 Организация: {ip_info.get('org', 'Неизвестно')}")
            print(f"🔄 Часовой пояс: {ip_info.get('timezone', 'Неизвестно')}")
            
            if ip_info.get('lat') and ip_info.get('lon'):
                maps_link = create_google_maps_link(ip_info['lat'], ip_info['lon'])
                print(f"🗺️  Google Maps: {maps_link}")
            
            print("\n📋 Дополнительная информация:")
            additional_info = get_additional_info(ip_address)
            for info in additional_info:
                print(f"   • {info}")
                
        else:
            print("[!] Не удалось получить информацию об IP")
            
        print("\n[+] Возврат в главное меню...")
    input("Нажмите Enter для продолжения...")
