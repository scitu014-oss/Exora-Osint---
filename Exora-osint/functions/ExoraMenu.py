import os
import sys
import time
import threading

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def rgb_color(r, g, b):
    return f'\033[38;2;{r};{g};{b}m'

def print_banner():
    banner_lines = [
        "███████╗██╗░░██╗░█████╗░██████╗░░█████╗░",
        "██╔════╝╚██╗██╔╝██╔══██╗██╔══██╗██╔══██╗",
        "█████╗░░░╚███╔╝░██║░░██║██████╔╝███████║",
        "██╔══╝░░░██╔██╗░██║░░██║██╔══██╗██╔══██║",
        "███████╗██╔╝╚██╗╚█████╔╝██║░░██║██║░░██║",
        "╚══════╝╚═╝░░╚═╝░╚════╝░╚═╝░░╚═╝╚═╝░░╚═╝"
    ]
    
    import time
    current_time = time.time()
    offset = int(current_time * 50) % 360
    
    for i, line in enumerate(banner_lines):
        colored_line = ""
        for char in line:
            if char != ' ':
                hue = (offset + i * 30) % 360
                r, g, b = hsl_to_rgb(hue, 100, 50)
                colored_line += rgb_color(r, g, b) + char
            else:
                colored_line += " "
        print(colored_line)
    print("\033[0m")

def print_static_banner():
    banner_lines = [
        "███████╗██╗░░██╗░█████╗░██████╗░░█████╗░",
        "██╔════╝╚██╗██╔╝██╔══██╗██╔══██╗██╔══██╗",
        "█████╗░░░╚███╔╝░██║░░██║██████╔╝███████║",
        "██╔══╝░░░██╔██╗░██║░░██║██╔══██╗██╔══██║",
        "███████╗██╔╝╚██╗╚█████╔╝██║░░██║██║░░██║",
        "╚══════╝╚═╝░░╚═╝░╚════╝░╚═╝░░╚═╝╚═╝░░╚═╝"
    ]
    
    for line in banner_lines:
        colored_line = ""
        for char in line:
            if char != ' ':
                colored_line += rgb_color(255, 0, 0) + char
            else:
                colored_line += " "
        print(colored_line)
    print("\033[0m")

def hsl_to_rgb(h, s, l):
    h = h / 360
    s = s / 100
    l = l / 100
    
    if s == 0:
        r = g = b = l
    else:
        def hue_to_rgb(p, q, t):
            if t < 0: t += 1
            if t > 1: t -= 1
            if t < 1/6: return p + (q - p) * 6 * t
            if t < 1/2: return q
            if t < 2/3: return p + (q - p) * (2/3 - t) * 6
            return p
        
        q = l * (1 + s) if l < 0.5 else l + s - l * s
        p = 2 * l - q
        r = hue_to_rgb(p, q, h + 1/3)
        g = hue_to_rgb(p, q, h)
        b = hue_to_rgb(p, q, h - 1/3)
    
    return int(r * 255), int(g * 255), int(b * 255)

def main_menu():
    while True:
        clear_screen()
        print_static_banner()
        print(" [1] Проверить IP-адрес")
        print(" [2] Проверить домен")
        print(" [3] Анализ личности")
        print(" [4] 🖼️  Извлечение метаданных из фото")
        print(" [5] 🔌 Сканирование портов (Shodan)")
        print(" [6] 🔍 Поиск уязвимостей и DNS")
        print(" [0] Exit")
        
        choice = input("\n EXORA > ")
        
        try:
            if choice == '1':
                from functions.IpChecker import run; run()
            elif choice == '2':
                from functions.DomenChecker import run; run()
            elif choice == '3':
                from functions.HumanChecker import run; run()
            elif choice == '4':
                from functions.MetadataExtractor import run; run()
            elif choice == '5':
                from functions.PortScanner import run; run()
            elif choice == '6':
                from functions.VulnerabilityFinder import run; run()
            elif choice == '0':
                print("[!] Выход...")
                break
            else:
                print("[!] Неверный выбор!")
                input("Нажмите Enter, чтобы продолжить...")
        except KeyboardInterrupt:
            print("\n[!] Операция отменена пользователем")
            input("Нажмите Enter, чтобы продолжить...")
        except ImportError as e:
            print(f"[!] Ошибка импорта: {str(e)}")
            input("Нажмите Enter, чтобы продолжить...")
        except Exception as e:
            print(f"[!] Ошибка: {str(e)}")
            import traceback
            traceback.print_exc()
            input("Нажмите Enter, чтобы продолжить...")
