import os
import requests
import socket
import re
import json
from datetime import datetime

try:
    import dns.resolver
except ImportError:
    dns = None

try:
    from functions.IpChecker import get_ip_info as fetch_ip_info
except ImportError:
    fetch_ip_info = None

def get_domain_info(domain):
    info = {}

    try:
        ip = socket.gethostbyname(domain)
        info['ip'] = ip
    except Exception:
        info['ip'] = None

    try:
        info.update(get_whois_info(domain))
    except Exception:
        pass
    try:
        info.update(get_ssl_info(domain))
    except Exception:
        pass
    try:
        info.update(get_http_info(domain))
    except Exception:
        pass

    try:
        dns_records = get_dns_records(domain)
        info['dns_records'] = dns_records
    except Exception:
        info['dns_records'] = {}

    if dns and info.get('dns_records') and info['dns_records'].get('NS'):
        transfers = []
        for ns in info['dns_records']['NS']:
            try:
                axfr = dns.query.xfr(ns, domain, lifetime=10)
                for rr in axfr:
                    transfers.append(str(rr))
            except Exception:
                pass
        if transfers:
            info['zone_transfer'] = transfers

    if info.get('ip'):
        ip = info['ip']
        if fetch_ip_info:
            ip_geo = fetch_ip_info(ip)
            if ip_geo:
                info['ip_geo'] = ip_geo
        else:
            info['ip_geo'] = get_ip_api_info(ip)

        info['reverse_domains'] = reverse_ip_lookup(ip)

    return info

def get_whois_info(domain):
    try:
        response = requests.get(f"https://api.whoisjson.com/v1/{domain}", timeout=10)
        if response.status_code == 200:
            data = response.json()
            return {
                'registrar': data.get('registrar', 'Неизвестно'),
                'created_date': data.get('created_date', 'Неизвестно'),
                'expiry_date': data.get('expiry_date', 'Неизвестно'),
                'nameservers': data.get('nameservers', []),
                'status': data.get('status', 'Неизвестно')
            }
    except:
        pass
    return {
        'registrar': 'Не удалось получить',
        'created_date': 'Не удалось получить',
        'expiry_date': 'Не удалось получить',
        'nameservers': [],
        'status': 'Не удалось получить'
    }

def get_ssl_info(domain):
    try:
        response = requests.get(f"https://{domain}", timeout=5, verify=False)
        if response.status_code == 200:
            return {
                'ssl_valid': True,
                'https_available': True
            }
    except:
        pass
    
    return {
        'ssl_valid': False,
        'https_available': False
    }

def get_http_info(domain):
    http_info = {}
    
    try:
        response = requests.get(f"http://{domain}", timeout=5)
        http_info['http_status'] = response.status_code
        http_info['http_available'] = True
    except:
        http_info['http_status'] = None
        http_info['http_available'] = False
    
    try:
        response = requests.get(f"https://{domain}", timeout=5, verify=False)
        http_info['https_status'] = response.status_code
        http_info['https_available'] = True
    except:
        http_info['https_status'] = None
        http_info['https_available'] = False
    
    return http_info


def get_dns_records(domain):
    records = {}
    if dns:
        for rtype in ['A', 'AAAA', 'MX', 'NS', 'TXT', 'CNAME', 'SOA']:
            try:
                answers = dns.resolver.resolve(domain, rtype, lifetime=5)
                records[rtype] = [str(r).rstrip('.') for r in answers]
            except Exception:
                records[rtype] = []
    else:
        try:
            resp = requests.get(f"https://api.hackertarget.com/dnslookup/?q={domain}", timeout=10)
            if resp.status_code == 200:
                for line in resp.text.splitlines():
                    parts = line.split(',')
                    if len(parts) >= 2:
                        rtype = parts[0].strip()
                        val = parts[1].strip()
                        records.setdefault(rtype, []).append(val)
        except Exception:
            pass
    return records


def get_ip_api_info(ip):
    try:
        resp = requests.get(f"http://ip-api.com/json/{ip}", timeout=10)
        data = resp.json()
        if data.get('status') == 'success':
            return data
    except Exception:
        pass
    return None


def reverse_ip_lookup(ip):
    domains = []
    try:
        resp = requests.get(f"https://api.hackertarget.com/reverseiplookup/?q={ip}", timeout=10)
        if resp.status_code == 200:
            domains = resp.text.splitlines()
    except Exception:
        pass
    return domains


def get_subdomains(domain, wordlist_path=None, use_crtsh=True):
    subdomains = set()
    common_subdomains = [
        'www', 'mail', 'ftp', 'admin', 'api', 'blog', 'shop', 'test',
        'dev', 'webmail', 'smtp', 'm', 'secure', 'server', 'mobile',
        'portal', 'www2', 'ns1', 'ns2', 'cpanel', 'web', 'vpn'
    ]

    for sub in common_subdomains:
        try:
            full = f"{sub}.{domain}"
            socket.gethostbyname(full)
            subdomains.add(full)
        except Exception:
            pass

    if wordlist_path:
        try:
            with open(wordlist_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    sub = line.strip()
                    if not sub or sub.startswith('#'):
                        continue
                    full = f"{sub}.{domain}"
                    try:
                        socket.gethostbyname(full)
                        subdomains.add(full)
                    except Exception:
                        pass
        except Exception:
            pass

    if use_crtsh:
        try:
            resp = requests.get(f"https://crt.sh/?q=%25.{domain}&output=json", timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                for entry in data:
                    name = entry.get('name_value', '')
                    for n in name.split('\n'):
                        n = n.strip()
                        if n.endswith(domain) and n.count('.') >= domain.count('.'):
                            try:
                                socket.gethostbyname(n)
                                subdomains.add(n)
                            except Exception:
                                pass
        except Exception:
            pass

    return sorted(subdomains)

def clean_domain(domain):
    domain = domain.lower().strip()

    if domain.startswith('http://'):
        domain = domain[7:]
    elif domain.startswith('https://'):
        domain = domain[8:]

    if domain.startswith('www.'):
        domain = domain[4:]

    domain = domain.split('/')[0]

    try:
        import idna
        domain = idna.decode(domain)
    except Exception:
        pass

    return domain

def is_valid_domain(domain):
    domain = clean_domain(domain)

    if not domain or len(domain) > 253:
        return False

    if '.' not in domain:
        return False

    try:
        import idna
        ascii_dom = idna.encode(domain).decode('ascii')
    except Exception:
        return False

    pattern = r'^[a-zA-Z0-9\-\.]+$'
    if not re.match(pattern, ascii_dom):
        return False

    if ascii_dom.startswith('.') or ascii_dom.endswith('.'):
        return False

    if '..' in ascii_dom:
        return False

    for label in ascii_dom.split('.'):
        if len(label) == 0 or len(label) > 63:
            return False

    return True

def run():
    print("\n" + "="*50)
    print("          ПРОВЕРКА ДОМЕНА")
    print("="*50)
    
    while True:
        domain_input = input("\nВведите домен или URL (например example.com или https://site.com) или 'back' для возврата: ").strip()
        
        if domain_input.lower() == 'back':
            break
            
        if not is_valid_domain(domain_input):
            print("[!] Неверный формат домена")
            print("    Примеры корректных форматов:")
            print("    • example.com")
            print("    • https://site.com")
            print("    • http://www.domain.org/path")
            continue
            
        domain = clean_domain(domain_input)
            
        print(f"\n[+] Проверяю домен: {domain}")
        print("-" * 40)
        
        domain_info = get_domain_info(domain)
        
        print(f"🌐 Домен: {domain}")
        print(f"🔗 Оригинальный ввод: {domain_input}")
        if domain_info.get('ip'):
            print(f"📍 IP-адрес: {domain_info['ip']}")
        else:
            print("📍 IP-адрес: Не удалось определить")
        
        print(f"\n📋 WHOIS информация:")
        print(f"   • Регистратор: {domain_info.get('registrar', 'Неизвестно')}")
        print(f"   • Дата создания: {domain_info.get('created_date', 'Неизвестно')}")
        print(f"   • Дата истечения: {domain_info.get('expiry_date', 'Неизвестно')}")
        print(f"   • Статус: {domain_info.get('status', 'Неизвестно')}")
        
        nameservers = domain_info.get('nameservers', [])
        if nameservers:
            print(f"   • NS серверы: {', '.join(nameservers)}")
        else:
            print("   • NS серверы: Не удалось получить")
        
        if dns_recs:
            print("\n🗄️  DNS записи:")
            for rtype, vals in dns_recs.items():
                if vals:
                    print(f"   • {rtype}: {', '.join(vals)}")

        if domain_info.get('zone_transfer'):
            print("\n⚠️  Успешный зональный перенос (AXFR):")
            for rr in domain_info['zone_transfer']:
                print(f"   {rr}")

        print(f"\n🌍 Доступность:")
        http_status = domain_info.get('http_status')
        https_status = domain_info.get('https_status')
        
        if http_status:
            print(f"   • HTTP: Доступен (статус {http_status})")
        else:
            print("   • HTTP: Недоступен")
            
        if https_status:
            print(f"   • HTTPS: Доступен (статус {https_status})")
        else:
            print("   • HTTPS: Недоступен")
        
        print(f"   • SSL сертификат: {'Действителен' if ssl_valid else 'Недействителен/Отсутствует'}")

        if domain_info.get('ip_geo'):
            geo = domain_info['ip_geo']
            print("\n📍 IP информация:")
            for key in ['country', 'regionName', 'city', 'zip', 'isp', 'org', 'timezone', 'as']:
                if geo.get(key):
                    print(f"   • {key}: {geo.get(key)}")

        if rev:
            print("\n🔁 Другие домены на том же IP:")
            for d in rev:
                print(f"   • {d}")

        print(f"\n🔍 Поиск поддоменов:")
        ext = input("   Выполнить расширенный поиск поддоменов? (вкл. crt.sh и/или словарь) [y/N]: ").strip().lower()
        if ext == 'y' or ext == 'yes':
            wl = input("   Путь к словарю слов (или Enter для пропуска): ").strip()
            if not wl:
                wl = os.path.join(os.path.dirname(__file__), 'subdomains.txt')
                if not os.path.isfile(wl):
                    wl = None
            use_cr = input("   Использовать crt.sh для сбора имен? [Y/n]: ").strip().lower()
            use_cr = not (use_cr == 'n' or use_cr == 'no')
            subdomains = get_subdomains(domain, wordlist_path=wl, use_crtsh=use_cr)
        else:
            subdomains = get_subdomains(domain)

        if subdomains:
            for subdomain in subdomains:
                print(f"   • {subdomain}")
        else:
            print("   • Поддомены не найдены")
        
        print(f"\n🔗 Полезные ссылки:")
        print(f"   • WHOIS: https://who.is/whois/{domain}")
        print(f"   • DNS проверка: https://dnschecker.org/#{domain}")
        print(f"   • Проверка SSL: https://www.ssllabs.com/ssltest/analyze.html?d={domain}")
        if domain_info.get('ip'):
            print(f"   • IP информация: https://ipinfo.io/{domain_info['ip']}")
            print(f"   • Другие домены на IP: https://viewdns.info/reverseip/?host={domain_info['ip']}")
            print(f"   • ASN/расположение IP: https://ip-api.com/{domain_info['ip']}")
        
        print("\n" + "="*50)
        
    print("\n[+] Возврат в главное меню...")
    input("Нажмите Enter для продолжения...")
