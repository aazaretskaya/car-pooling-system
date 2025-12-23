#!/usr/bin/env python3
import os
import time
import requests
import json

BASE_URL = "http://localhost:8000/api"

def wait_for_server():
    """Ожидание запуска сервера"""
    print("⏳ Ожидание запуска сервера...")
    for i in range(10):
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=5)
            if response.status_code == 200:
                print("✅ Сервер запущен")
                return True
        except:
            pass
        time.sleep(2)
        print(f"  Попытка {i+1}/10...")
    print("❌ Сервер не запущен")
    return False

def load_file(table_name, filename, expected_success=1):
    """Загрузка CSV файла"""
    filepath = f"proper_csv_files/{filename}"
    
    if not os.path.exists(filepath):
        print(f"❌ Файл не найден: {filepath}")
        return False
    
    print(f"
📤 Загрузка: {table_name} -> {filename}")
    print("=" * 60)
    
    try:
        with open(filepath, 'rb') as f:
            files = {'file': (filename, f, 'text/csv')}
            data = {'table_name': table_name}
            
            response = requests.post(f"{BASE_URL}/batch-import/", files=files, data=data, timeout=30)
        
        print(f"📊 Статус: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"📋 Результат:")
            print(f"   Всего записей: {result['total_records']}")
            print(f"   Успешно: {result['success_count']}")
            print(f"   Ошибок: {result['error_count']}")
            
            if result['success_count'] >= expected_success:
                print("✅ Успешно загружено")
            else:
                print("⚠️  Загружено меньше записей чем ожидалось")
            
            if result['errors']:
                print(f"
❌ Ошибки:")
                for error in result['errors'][:3]:  # Показываем первые 3 ошибки
                    print(f"   • {error}")
                if len(result['errors']) > 3:
                    print(f"   ... и еще {len(result['errors']) - 3} ошибок")
            
            return result['success_count'] >= expected_success
        else:
            print(f"❌ Ошибка сервера:")
            try:
                error_detail = response.json()
                print(f"   {json.dumps(error_detail, indent=2, ensure_ascii=False)}")
            except:
                print(f"   {response.text}")
            return False
                
    except Exception as e:
        print(f"❌ Ошибка при отправке файла: {e}")
        return False

def main():
    """Основная функция"""
    print("🚗 ТЕСТИРОВАНИЕ БАТЧЕВОЙ ЗАГРУЗКИ CSV ФАЙЛОВ")
    print("=" * 60)
    
    # Проверяем сервер
    if not wait_for_server():
        return
    
    print("
📋 ПОШАГОВАЯ ЗАГРУЗКА В ПРАВИЛЬНОМ ПОРЯДКЕ:")
    print("=" * 60)
    
    # 1. Загружаем пользователей
    print("
1. 🧑 Загрузка пользователей...")
    if not load_file("users", "users_success.csv", expected_success=3):
        print("❌ Остановка: не удалось загрузить пользователей")
        return
    
    # 2. Загружаем машины
    print("
2. 🚗 Загрузка машин...")
    if not load_file("cars", "cars_success.csv", expected_success=2):
        print("⚠️  Продолжаем, но могут быть проблемы с foreign keys")
    
    # 3. Загружаем адреса
    print("
3. 🏠 Загрузка адресов...")
    if not load_file("addresses", "addresses_success.csv", expected_success=2):
        print("⚠️  Продолжаем, но могут быть проблемы с foreign keys")
    
    # 4. Загружаем поездки
    print("
4. 🚕 Загрузка поездок...")
    if not load_file("trips", "trips_success.csv", expected_success=1):
        print("❌ Остановка: не удалось загрузить поездки")
        return
    
    # 5. Загружаем бронирования
    print("
5. 📅 Загрузка бронирований...")
    if not load_file("bookings", "bookings_success.csv", expected_success=1):
        print("⚠️  Не удалось загрузить бронирования, но продолжаем")
    
    # 6. Загружаем платежи
    print("
6. 💰 Загрузка платежей...")
    if not load_file("payments", "payments_success.csv", expected_success=1):
        print("⚠️  Не удалось загрузить платежи, но продолжаем")
    
    # 7. Загружаем отзывы
    print("
7. ⭐ Загрузка отзывов...")
    if not load_file("reviews", "reviews_success.csv", expected_success=1):
        print("⚠️  Не удалось загрузить отзывы")
    
    print("
" + "=" * 60)
    print("✅ ОСНОВНАЯ ЗАГРУЗКА ЗАВЕРШЕНА")
    print("=" * 60)
    
    # Тестирование ошибок
    test_errors = input("
🧪 Протестировать загрузку с ошибками? (y/n): ").strip().lower()
    if test_errors == 'y':
        print("
" + "=" * 60)
        print("🧪 ТЕСТИРОВАНИЕ ОШИБОК:")
        print("=" * 60)
        
        error_files = [
            ("users", "users_errors.csv"),
            ("cars", "cars_errors.csv"),
            ("addresses", "addresses_errors.csv"),
            ("trips", "trips_errors.csv"),
            ("bookings", "bookings_errors.csv"),
            ("payments", "payments_errors.csv"),
            ("reviews", "reviews_errors.csv")
        ]
        
        for table, filename in error_files:
            print(f"
🔴 Тест ошибок для {table}:")
            load_file(table, filename, expected_success=0)
    
    print("
" + "=" * 60)
    print("📊 ПРОВЕРКА РЕЗУЛЬТАТОВ:")
    print("=" * 60)
    
    # Проверяем загруженные данные
    tables_to_check = ["users", "cars", "addresses", "trips", "bookings", "payments", "reviews"]
    
    for table in tables_to_check:
        try:
            response = requests.get(f"{BASE_URL}/{table}/", timeout=5)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    # Фильтруем тестовые данные
                    test_items = []
                    if table == "users":
                        test_items = [u for u in data if u.get('username', '').startswith('csv_')]
                    elif table == "cars":
                        test_items = [c for c in data if c.get('license_plate', '').startswith('CSV')]
                    elif table == "addresses":
                        test_items = [a for a in data if a.get('postal_code', '') in ['101001', '190001']]
                    elif table == "trips":
                        test_items = [t for t in data if 'Тестовая поездка' in str(t.get('description', ''))]
                    elif table == "bookings":
                        test_items = [b for b in data if b.get('total_price') == 3001.00]
                    elif table == "payments":
                        test_items = [p for p in data if p.get('transaction_id', '').startswith('TRXCSV')]
                    elif table == "reviews":
                        test_items = [r for r in data if 'тестовая' in str(r.get('comment', '')).lower()]
                    
                    print(f"  {table}: {len(data)} всего, {len(test_items)} тестовых")
                else:
                    print(f"  {table}: получен не список")
        except Exception as e:
            print(f"  {table}: ошибка проверки - {str(e)[:50]}")
    
    print("
" + "=" * 60)
    print("🎉 ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("=" * 60)
    
    print("
📋 КОМАНДЫ ДЛЯ ПРОВЕРКИ:")
    print('  curl "http://localhost:8000/api/users/?skip=0&limit=10"')
    print('  curl "http://localhost:8000/api/cars/?skip=0&limit=10"')
    print('  curl "http://localhost:8000/api/trips/?skip=0&limit=10"')
    print('  curl "http://localhost:8000/api/import-errors/"')
    print('
🌐 Swagger UI: http://localhost:8000/api/docs')

if __name__ == "__main__":
    main()
