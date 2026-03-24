import os
import sys
from functions.ExoraMenu import main_menu

def start_app():
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n[!] Выход из программы...")
        sys.exit(0)

if __name__ == "__main__":
    start_app()
