import os
import json
import sys
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import piexif
    PIEXIF_AVAILABLE = True
except ImportError:
    PIEXIF_AVAILABLE = False

try:
    import exifread
    EXIFREAD_AVAILABLE = True
except ImportError:
    EXIFREAD_AVAILABLE = False


class MetadataExtractor:
    
    def __init__(self):
        self.file_path = None
        self.metadata = {}
        self.gps_data = {}
        self.exif_data = {}
        
    def extract_all(self, file_path: str) -> dict:
        if not os.path.exists(file_path):
            return {'error': f'Файл не найден: {file_path}'}
        
        self.file_path = file_path
        self.metadata = {}
        self.gps_data = {}
        self.exif_data = {}
        
        print(f"\n📸 Извлечение метаданных: {os.path.basename(file_path)}\n")
        print("="*70)
        
        self._extract_file_info()
        
        if PIL_AVAILABLE:
            self._extract_exif_pil()
        
        if EXIFREAD_AVAILABLE:
            self._extract_exif_detailed()
        
        self._extract_gps_data()
        
        self._extract_other_metadata()
        
        return self.metadata
    
    def _extract_file_info(self):
        try:
            stat_info = os.stat(self.file_path)
            
            file_info = {
                'имя_файла': os.path.basename(self.file_path),
                'путь': self.file_path,
                'расширение': os.path.splitext(self.file_path)[1],
                'размер_байт': stat_info.st_size,
                'размер_кб': round(stat_info.st_size / 1024, 2),
                'дата_создания': datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
                'дата_изменения': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                'дата_доступа': datetime.fromtimestamp(stat_info.st_atime).isoformat(),
            }
            
            try:
                image = Image.open(self.file_path)
                file_info['ширина'] = image.width
                file_info['высота'] = image.height
                file_info['размеры'] = f"{image.width}x{image.height}"
                file_info['формат'] = image.format
                file_info['режим'] = image.mode
                image.close()
            except:
                pass
            
            self.metadata['информация_о_файле'] = file_info
            
            print("[+] ИНФОРМАЦИЯ О ФАЙЛЕ")
            print(f"    Имя: {file_info['имя_файла']}")
            print(f"    Размер: {file_info['размер_кб']} KB")
            if 'размеры' in file_info:
                print(f"    Размеры: {file_info['размеры']}")
            print(f"    Изменен: {file_info['дата_изменения']}")
            print()
            
        except Exception as e:
            print(f"[-] Ошибка при извлечении информации о файле: {str(e)}")
    
    def _extract_exif_pil(self):
        try:
            image = Image.open(self.file_path)
            exif_data = image._getexif()
            
            if not exif_data:
                image.close()
                return
            
            print("[+] EXIF ДАННЫЕ (PIL)")
            
            exif_dict = {}
            
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, tag_id)
                
                if tag_name == "GPSInfo":
                    self._parse_gps_data(value)
                    continue
                
                try:
                    if isinstance(value, bytes):
                        try:
                            value = value.decode('utf-8', errors='replace')
                        except:
                            value = str(value)
                    
                    exif_dict[tag_name] = value
                    
                    if tag_name in ['DateTime', 'DateTimeOriginal', 'Model', 'Make', 
                                    'Software', 'Orientation', 'ExposureTime', 'FNumber',
                                    'ISO', 'FocalLength', 'Flash', 'WhiteBalance']:
                        print(f"    {tag_name}: {value}")
                
                except Exception as e:
                    exif_dict[tag_name] = str(value)
            
            self.exif_data = exif_dict
            self.metadata['exif'] = exif_dict
            print()
            
            image.close()
            
        except Exception as e:
            pass
    
    def _extract_exif_detailed(self):
        try:
            with open(self.file_path, 'rb') as f:
                tags = exifread.process_file(f, details=False)
            
            if not tags:
                return
            
            print("[+] ПОДРОБНЫЕ EXIF ДАННЫЕ")
            
            detailed_exif = {}
            
            for tag, value in tags.items():
                if 'MakerNote' in tag or len(str(value)) > 1000:
                    continue
                
                detailed_exif[tag] = str(value)
                
                if any(x in tag for x in ['DateTime', 'Model', 'Make', 'LensModel', 
                                           'ISO', 'ExposureTime', 'FNumber', 'FocalLength']):
                    print(f"    {tag}: {value}")
            
            if detailed_exif:
                self.metadata['exif_detailed'] = detailed_exif
                print()
            
        except Exception as e:
            pass
    
    def _parse_gps_data(self, gps_info):
        try:
            gps_data = {}
            
            for tag_id, value in gps_info.items():
                tag_name = GPSTAGS.get(tag_id, tag_id)
                gps_data[tag_name] = value
            
            if 'GPSLatitude' in gps_data and 'GPSLongitude' in gps_data:
                lat = self._convert_to_degrees(gps_data['GPSLatitude'])
                lon = self._convert_to_degrees(gps_data['GPSLongitude'])
                
                if gps_data.get('GPSLatitudeRef') == 'S':
                    lat = -lat
                if gps_data.get('GPSLongitudeRef') == 'W':
                    lon = -lon
                
                self.gps_data = {
                    'latitude': lat,
                    'longitude': lon,
                    'coordinates': f"{lat}, {lon}",
                    'google_maps': f"https://maps.google.com/?q={lat},{lon}",
                    'яндex_maps': f"https://maps.yandex.ru/?ll={lon},{lat}&z=18"
                }
                
                self.metadata['gps'] = self.gps_data
        
        except Exception as e:
            pass
    
    def _convert_to_degrees(self, value):
        try:
            d, m, s = value
            return d + (m / 60.0) + (s / 3600.0)
        except:
            return value
    
    def _extract_gps_data(self):
        if not self.gps_data:
            return
        
        print("[+] GPS КООРДИНАТЫ")
        print(f"    Широта: {self.gps_data.get('latitude', 'N/A')}")
        print(f"    Долгота: {self.gps_data.get('longitude', 'N/A')}")
        print(f"    Google Maps: {self.gps_data.get('google_maps', 'N/A')}")
        print(f"    Яндекс Карты: {self.gps_data.get('яndex_maps', 'N/A')}")
        print()
    
    def _extract_other_metadata(self):
        try:
            image = Image.open(self.file_path)
            
            other_data = {}
            
            if hasattr(image, 'info') and image.info:
                print("[+] ДРУГИЕ МЕТАДАННЫЕ")
                
                for key, value in image.info.items():
                    if isinstance(value, (str, int, float, bool, type(None))):
                        other_data[key] = value
                        if len(str(value)) < 100:
                            print(f"    {key}: {value}")
                
                print()
            
            self.metadata['other'] = other_data
            image.close()
            
        except Exception as e:
            pass
    
    def print_summary(self):
        print("="*70)
        print("[✓] МЕТАДАННЫЕ УСПЕШНО ИЗВЛЕЧЕНЫ")
        print("="*70)
        
        if 'информация_о_файле' in self.metadata:
            info = self.metadata['информация_о_файле']
            print(f"\n📄 Файл: {info['имя_файла']}")
            print(f"   Размер: {info['размер_кб']} KB")
        
        if 'exif' in self.metadata:
            print("\n📷 EXIF данные найдены")
            exif = self.metadata['exif']
            if 'DateTime' in exif or 'DateTimeOriginal' in exif:
                dt = exif.get('DateTimeOriginal', exif.get('DateTime', 'N/A'))
                print(f"   Дата съемки: {dt}")
            if 'Model' in exif:
                print(f"   Модель камеры: {exif['Model']}")
            if 'Make' in exif:
                print(f"   Производитель: {exif['Make']}")
        
        if self.gps_data:
            print(f"\n🌍 GPS координаты найдены!")
            print(f"   Локация: {self.gps_data['coordinates']}")
            print(f"   🔗 {self.gps_data['google_maps']}")
        
        print("\n" + "="*70)
    
    def export_json(self, output_path: str = None):
        if not output_path:
            base_name = os.path.splitext(os.path.basename(self.file_path))[0]
            
            script_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(script_dir)
            export_dir = os.path.join(project_root, 'ExportData')
            if not os.path.exists(export_dir):
                os.makedirs(export_dir, exist_ok=True)
            
            output_path = os.path.join(export_dir, f"{base_name}_metadata.json")
        
        try:
            json_data = {}
            
            for key, value in self.metadata.items():
                try:
                    json.dumps(value)
                    json_data[key] = value
                except:
                    json_data[key] = str(value)
            
            output_dir = os.path.dirname(output_path)
            if not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n✅ Метаданные сохранены в: {output_path}")
            return output_path
            
        except PermissionError:
            print(f"\n❌ Отказано в доступе: {output_path}")
            print("   Попробуйте указать другой путь")
            return None
        except Exception as e:
            print(f"\n❌ Ошибка при экспорте: {str(e)}")
            return None


def run():
    import os
    
    print("\n" + "="*70)
    print("🖼️  ИЗВЛЕЧЕНИЕ МЕТАДАННЫХ ИЗ ИЗОБРАЖЕНИЙ")
    print("="*70)
    
    required = []
    if not PIL_AVAILABLE:
        required.append('Pillow')
    if not EXIFREAD_AVAILABLE:
        required.append('exifread')
    
    if required:
        print(f"\n⚠️  Требуются библиотеки: {', '.join(required)}")
        print("   Установите: pip install " + " ".join(required))
        print("\n   Продолжаю с доступными библиотеками...\n")
        input("Нажмите Enter для продолжения...")
    
    last_extractor = None
    
    while True:
        print("\n" + "="*70)
        print("📋 МЕНЮ")
        print("="*70)
        print(" [1] 📂 Выбрать файл")
        print(" [2] 📋 Просмотреть метаданные последнего файла")
        if last_extractor:
            print(" [3] 💾 Экспортировать в JSON")
        print(" [4] 🔍 Поиск файла по маске")
        print(" [0] ❌ Выход")
        
        choice = input("\nВыберите опцию: ").strip()
        
        if choice == '0':
            print("\n👋 До свидания!\n")
            break
        
        elif choice == '1':
            file_path = input("\n📂 Введите путь к изображению: ").strip().strip('"\'')
            
            if file_path:
                extractor = MetadataExtractor()
                metadata = extractor.extract_all(file_path)
                
                if 'error' not in metadata:
                    last_extractor = extractor
                    extractor.print_summary()
                    
                    export = input("\n💾 Экспортировать в JSON? (да/нет): ").strip().lower()
                    if export in ['да', 'y', 'yes', 'д']:
                        extractor.export_json()
                else:
                    print(f"\n❌ {metadata['error']}")
        
        elif choice == '2':
            if last_extractor:
                print("\n" + "="*70)
                print("📊 ПОСЛЕДНИЕ МЕТАДАННЫЕ")
                print("="*70)
                last_extractor.print_summary()
            else:
                print("\n⚠️  Сначала выберите файл (опция 1)")
        
        elif choice == '3':
            if last_extractor:
                custom_path = input("\n💾 Введите путь для сохранения (Enter для использования стандартного): ").strip().strip('"\'')
                if custom_path:
                    last_extractor.export_json(custom_path)
                else:
                    last_extractor.export_json()
            else:
                print("\n⚠️  Сначала выберите файл (опция 1)")
        
        elif choice == '4':
            search_path = input("\n📂 Путь для поиска: ").strip().strip('"\'')
            if not search_path:
                search_path = '.'
            
            if os.path.exists(search_path):
                print("\n🔍 Найденные изображения:")
                image_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff')
                found = False
                
                for root, dirs, files in os.walk(search_path):
                    for file in files:
                        if file.lower().endswith(image_extensions):
                            found = True
                            file_path = os.path.join(root, file)
                            size = os.path.getsize(file_path) / 1024
                            print(f"   • {file} ({size:.1f} KB)")
                            print(f"     📍 {file_path}")
                
                if not found:
                    print("   [!] Изображений не найдено")
            else:
                print(f"\n❌ Путь не найден: {search_path}")
        
        else:
            print("\n❌ Неверный выбор")
        
        if choice != '0':
            input("\nНажмите Enter для продолжения...")


if __name__ == '__main__':
    run()
