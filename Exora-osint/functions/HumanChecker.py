import re
import requests
from urllib.parse import quote
import time
import json
import os
from typing import Dict, List
import concurrent.futures

class AdvancedPersonFinder:
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.timeout = 8
        self.tiktok_email = None
        self.tiktok_password = None
        self._load_credentials()
    
    def _load_credentials(self):
        try:
            data_file = os.path.join(os.path.dirname(__file__), '..', 'data.txt')
            if os.path.exists(data_file):
                with open(data_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if 'TIKTOK' in content:
                        parts = content.split('Email')
                        if len(parts) > 1:
                            email = parts[1].strip().split()[0]
                            pwd_part = parts[1].split('PASSWORD')
                            if len(pwd_part) > 1:
                                password = pwd_part[1].strip()
                                self.tiktok_email = email
                                self.tiktok_password = password
        except:
            pass
    
    
    def search_email_instagram(self, email: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.instagram.com/api/v1/users/lookup/?username_or_email_or_phone_number={quote(email)}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if 'user' in data:
                    results.append({
                        'platform': 'Instagram',
                        'type': 'email_search',
                        'username': data['user'].get('username'),
                        'name': data['user'].get('full_name'),
                        'url': f"https://www.instagram.com/{data['user'].get('username')}"
                    })
        except:
            pass
        return results
    
    def search_email_github(self, email: str) -> List[Dict]:
        results = []
        try:
            url = f"https://api.github.com/search/users?q={quote(email)}&per_page=5"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if 'items' in data:
                    for user in data['items']:
                        results.append({
                            'platform': 'GitHub',
                            'type': 'email_search',
                            'username': user.get('login'),
                            'url': user.get('html_url')
                        })
        except:
            pass
        return results
    
    def search_email_twitter(self, email: str) -> List[Dict]:
        results = []
        try:
            search_url = f"https://twitter.com/search?q={quote(email)}&src=typed_query"
            response = self.session.get(search_url, timeout=self.timeout)
            if response.status_code == 200 and 'twitter' in response.text:
                results.append({
                    'platform': 'Twitter',
                    'type': 'email_search',
                    'url': search_url,
                    'note': 'Поиск по email'
                })
        except:
            pass
        return results
    
    def search_email_haveibeenpwned(self, email: str) -> List[Dict]:
        results = []
        try:
            url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{quote(email)}"
            response = self.session.get(url, timeout=self.timeout, headers={
                'User-Agent': 'Mozilla/5.0'
            })
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    for breach in data:
                        results.append({
                            'platform': 'HaveIBeenPwned',
                            'type': 'breach',
                            'breach_name': breach.get('Name'),
                            'breach_date': breach.get('BreachDate'),
                            'severity': 'HIGH'
                        })
        except:
            pass
        return results
    
    def search_email_dehashed(self, email: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.dehashed.com/search?query={quote(email)}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200 and email.lower() in response.text.lower():
                results.append({
                    'platform': 'Dehashed',
                    'type': 'database_search',
                    'email': email,
                    'url': url,
                    'note': 'Найдено в взломанных базах'
                })
        except:
            pass
        return results
    
    def search_email_clearbit(self, email: str) -> List[Dict]:
        results = []
        try:
            url = f"https://clearbit.com/api/v1/people/find?email={quote(email)}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if 'person' in data:
                    person = data['person']
                    results.append({
                        'platform': 'Clearbit',
                        'type': 'email_search',
                        'name': person.get('name', {}).get('fullName'),
                        'title': person.get('title'),
                        'phone': person.get('phone'),
                        'location': person.get('location'),
                        'linkedin': person.get('linkedin', {}).get('handle')
                    })
        except:
            pass
        return results
    
    
    def search_phone_numverify(self, phone: str) -> List[Dict]:
        results = []
        try:
            url = f"https://apilayer.net/api/validate?access_key=free&number={quote(phone)}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get('valid'):
                    results.append({
                        'platform': 'NumVerify',
                        'type': 'phone_lookup',
                        'number': phone,
                        'country': data.get('country_name'),
                        'carrier': data.get('carrier'),
                        'line_type': data.get('line_type'),
                        'international_format': data.get('international_format')
                    })
        except:
            pass
        return results
    
    def search_phone_truecaller(self, phone: str) -> List[Dict]:
        results = []
        try:
            clean_phone = ''.join(filter(str.isdigit, phone))
            url = f"https://truecaller.com/search/query/?q={clean_phone}&countryCode=US"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                results.append({
                    'platform': 'TrueCaller',
                    'type': 'phone_search',
                    'phone': phone,
                    'url': url,
                    'note': 'TrueCaller база'
                })
        except:
            pass
        return results
    
    def search_phone_instagram(self, phone: str) -> List[Dict]:
        results = []
        try:
            clean_phone = ''.join(filter(str.isdigit, phone))
            url = f"https://www.instagram.com/api/v1/users/lookup/?phone_number={clean_phone}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if 'user' in data:
                    results.append({
                        'platform': 'Instagram',
                        'type': 'phone_search',
                        'username': data['user'].get('username'),
                        'url': f"https://www.instagram.com/{data['user'].get('username')}"
                    })
        except:
            pass
        return results
    
    def search_phone_facebook(self, phone: str) -> List[Dict]:
        results = []
        try:
            clean_phone = ''.join(filter(str.isdigit, phone))
            url = f"https://www.facebook.com/search/?q={clean_phone}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                results.append({
                    'platform': 'Facebook',
                    'type': 'phone_search',
                    'phone': phone,
                    'url': url
                })
        except:
            pass
        return results
    
    
    def search_username_everywhere(self, username: str) -> List[Dict]:
        results = []
        
        platforms = {
            'GitHub': f"https://github.com/{username}",
            'Twitter': f"https://twitter.com/{username}",
            'Reddit': f"https://www.reddit.com/user/{username}",
            'Instagram': f"https://www.instagram.com/{username}",
            'TikTok': f"https://www.tiktok.com/@{username}",
            'YouTube': f"https://www.youtube.com/@{username}",
            'Twitch': f"https://www.twitch.tv/{username}",
            'Patreon': f"https://www.patreon.com/{username}",
            'Tumblr': f"https://{username}.tumblr.com",
            'Medium': f"https://medium.com/@{username}",
            'Dev.to': f"https://dev.to/{username}",
            'Pinterest': f"https://www.pinterest.com/{username}",
            'Flickr': f"https://www.flickr.com/photos/{username}",
            'Foursquare': f"https://foursquare.com/user/{username}",
            'Keybase': f"https://keybase.io/{username}",
        }
        
        for platform, url in platforms.items():
            try:
                response = self.session.get(url, timeout=5)
                
                if response.status_code == 200:
                    if 'not found' not in response.text.lower() and 'does not exist' not in response.text.lower():
                        results.append({
                            'platform': platform,
                            'type': 'username_found',
                            'username': username,
                            'url': url,
                            'status': 'FOUND'
                        })
                
                time.sleep(0.3)
            except:
                pass
        
        return results
    
    def search_username_kik(self, username: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.kik.com/profile/{username}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200 and 'not found' not in response.text.lower():
                results.append({
                    'platform': 'Kik',
                    'type': 'username_search',
                    'username': username,
                    'url': url
                })
        except:
            pass
        return results
    
    def search_username_discord(self, username: str) -> List[Dict]:
        results = []
        try:
            url = f"https://discordlookup.mesavirep.xyz/v1/user/{quote(username)}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                results.append({
                    'platform': 'Discord',
                    'type': 'username_search',
                    'username': username,
                    'data': response.json()
                })
        except:
            pass
        return results
    
    def search_name_pipl(self, name: str, email: str = None, phone: str = None) -> List[Dict]:
        results = []
        try:
            params = {'name': name}
            if email:
                params['email'] = email
            if phone:
                params['phone'] = phone
            
            url = f"https://pipl.com/search?"
            response = self.session.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                results.append({
                    'platform': 'Pipl',
                    'type': 'name_search',
                    'name': name,
                    'url': url,
                    'note': 'Результаты поиска на Pipl'
                })
        except:
            pass
        return results
    
    def search_name_google(self, name: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.google.com/search?q={quote(name)}"
            response = self.session.get(url, timeout=self.timeout)
            
            if response.status_code == 200:
                results.append({
                    'platform': 'Google',
                    'type': 'name_search',
                    'name': name,
                    'url': url,
                    'results': 'Поиск в Google по имени'
                })
        except:
            pass
        return results
    
    def search_name_bing(self, name: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.bing.com/search?q={quote(name)}"
            response = self.session.get(url, timeout=self.timeout)
            
            if response.status_code == 200:
                results.append({
                    'platform': 'Bing',
                    'type': 'name_search',
                    'name': name,
                    'url': url
                })
        except:
            pass
        return results
    
    def search_username_linkedin(self, name: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.linkedin.com/search/results/people/?keywords={quote(name)}"
            results.append({
                'platform': 'LinkedIn',
                'type': 'name_search',
                'name': name,
                'url': url,
                'note': 'Поиск на LinkedIn'
            })
        except:
            pass
        return results
    
    def search_username_facebook(self, name: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.facebook.com/search/people/?q={quote(name)}"
            results.append({
                'platform': 'Facebook',
                'type': 'name_search',
                'name': name,
                'url': url
            })
        except:
            pass
        return results
    
    def search_username_instagram_name(self, name: str) -> List[Dict]:
        results = []
        try:
            url = f"https://www.instagram.com/web/search/topsearch/?query={quote(name)}"
            response = self.session.get(url, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                if 'users' in data:
                    for user in data['users'][:5]:
                        results.append({
                            'platform': 'Instagram',
                            'type': 'name_search',
                            'username': user.get('user', {}).get('username'),
                            'name': user.get('user', {}).get('full_name'),
                            'url': f"https://www.instagram.com/{user.get('user', {}).get('username')}"
                        })
        except:
            pass
        return results
    
    
    def search_by_email(self, email: str) -> Dict:
        results = {
            'query': email,
            'type': 'email',
            'results': [],
            'breaches': []
        }
        
        print("🔍 Поиск по Email...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = {
                'instagram': executor.submit(self.search_email_instagram, email),
                'github': executor.submit(self.search_email_github, email),
                'twitter': executor.submit(self.search_email_twitter, email),
                'clearbit': executor.submit(self.search_email_clearbit, email),
            }
            
            for name, future in futures.items():
                try:
                    res = future.result()
                    if res:
                        results['results'].extend(res)
                        print(f"   ✅ {name.upper()}")
                except:
                    pass
        
        breach_results = self.search_email_haveibeenpwned(email)
        if breach_results:
            results['breaches'].extend(breach_results)
            print(f"   ⚠️ НАЙДЕНО В ВЗЛОМАННЫХ БАЗАХ: {len(breach_results)}")
        
        return results
    
    def search_by_phone(self, phone: str) -> Dict:
        results = {
            'query': phone,
            'type': 'phone',
            'results': [],
            'info': {}
        }
        
        print("🔍 Поиск по Телефону...")
        
        info_results = self.search_phone_numverify(phone)
        if info_results:
            results['info'] = info_results[0]
            print(f"   ✅ Информация о номере получена")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                'instagram': executor.submit(self.search_phone_instagram, phone),
                'facebook': executor.submit(self.search_phone_facebook, phone),
                'truecaller': executor.submit(self.search_phone_truecaller, phone),
            }
            
            for name, future in futures.items():
                try:
                    res = future.result()
                    if res:
                        results['results'].extend(res)
                        print(f"   ✅ {name.upper()}")
                except:
                    pass
        
        return results
    
    def search_by_username(self, username: str) -> Dict:
        results = {
            'query': username,
            'type': 'username',
            'results': [],
            'found_on': []
        }
        
        print("🔍 Поиск по Юзернейму...")
        
        everywhere = self.search_username_everywhere(username)
        if everywhere:
            results['found_on'] = everywhere
            found_count = len([r for r in everywhere if r.get('status') == 'FOUND'])
            print(f"   ✅ Найдено на {found_count} платформах")
        
        additional = self.search_username_kik(username)
        if additional:
            results['results'].extend(additional)
        
        return results
    
    def search_by_name(self, name: str) -> Dict:
        results = {
            'query': name,
            'type': 'name',
            'results': [],
            'search_engines': []
        }
        
        print("🔍 Поиск по Имени...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = {
                'instagram': executor.submit(self.search_username_instagram_name, name),
                'linkedin': executor.submit(self.search_username_linkedin, name),
                'facebook': executor.submit(self.search_username_facebook, name),
                'pipl': executor.submit(self.search_name_pipl, name),
                'google': executor.submit(self.search_name_google, name),
                'bing': executor.submit(self.search_name_bing, name),
            }
            
            for platform, future in futures.items():
                try:
                    res = future.result()
                    if res:
                        results['results'].extend(res)
                        print(f"   ✅ {platform.upper()}")
                except:
                    pass
        
        return results
    
    def print_results(self, results: Dict):
        print("\n" + "="*70)
        print("📊 РЕЗУЛЬТАТЫ ПОИСКА ИНФОРМАЦИИ О ЛИЧНОСТИ")
        print("="*70)
        
        search_type = results.get('type', 'unknown').upper()
        query = results.get('query', '')
        
        print(f"\n🔍 Тип поиска: {search_type}")
        print(f"📝 Запрос: {query}\n")
        
        all_results = results.get('results', []) + results.get('found_on', [])
        
        if all_results:
            print("="*70)
            print("✅ НАЙДЕННЫЕ РЕЗУЛЬТАТЫ:")
            print("="*70)
            
            for i, result in enumerate(all_results, 1):
                print(f"\n{i}. 📱 {result.get('platform', 'Unknown')}")
                
                for key, value in result.items():
                    if key not in ['platform', 'type']:
                        if value:
                            print(f"   • {key.replace('_', ' ').title()}: {value}")
        
        breaches = results.get('breaches', [])
        if breaches:
            print("\n" + "="*70)
            print("⚠️ НАЙДЕНО В ВЗЛОМАННЫХ БАЗАХ:")
            print("="*70)
            for breach in breaches:
                print(f"\n🔴 {breach.get('breach_name')}")
                print(f"   Дата: {breach.get('breach_date')}")
                print(f"   Критичность: {breach.get('severity')}")
        
        if results.get('info'):
            info = results['info']
            print("\n" + "="*70)
            print("📞 ИНФОРМАЦИЯ О НОМЕРЕ:")
            print("="*70)
            for key, value in info.items():
                if key not in ['platform', 'type', 'data']:
                    print(f"   • {key.replace('_', ' ').title()}: {value}")
        
        print("\n" + "="*70 + "\n")

def run():
    finder = AdvancedPersonFinder()
    
    while True:
        try:
            print("\n" + "="*70)
            print("🔍 ПРОДВИНУТЫЙ ПОИСК ИНФОРМАЦИИ О ЛИЧНОСТИ")
            print("="*70)
            print("\nВыберите тип поиска:")
            print("  [1] 📧 По EMAIL адресу")
            print("  [2] 📱 По НОМЕРУ ТЕЛЕФОНА")
            print("  [3] 👤 По ЮЗЕРНЕЙМУ")
            print("  [4] 👨 По ПОЛНОМУ ИМЕНИ")
            print("  [0] Выход\n")
            
            choice = input("Выбор: ").strip()
            
            if choice == '0':
                print("👋 До свидания!")
                break
            
            elif choice == '1':
                email = input("📧 Введите email: ").strip()
                if email:
                    results = finder.search_by_email(email)
                    time.sleep(1)
                    finder.print_results(results)
            
            elif choice == '2':
                phone = input("📱 Введите номер телефона: ").strip()
                if phone:
                    results = finder.search_by_phone(phone)
                    time.sleep(1)
                    finder.print_results(results)
            
            elif choice == '3':
                username = input("👤 Введите юзернейм: ").strip()
                if username:
                    results = finder.search_by_username(username)
                    time.sleep(1)
                    finder.print_results(results)
            
            elif choice == '4':
                name = input("👨 Введите полное имя: ").strip()
                if name:
                    results = finder.search_by_name(name)
                    time.sleep(1)
                    finder.print_results(results)
            
            else:
                print("[!] Неверный выбор")
            
            input("\nEnter для продолжения...")
        
        except KeyboardInterrupt:
            print("\n\n[!] Отменено")
            break
        except Exception as e:
            print(f"[!] Ошибка: {str(e)}")
            input("Enter для продолжения...")

if __name__ == "__main__":
    run()
