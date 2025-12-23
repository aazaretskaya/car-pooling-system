#!/usr/bin/env python3
import csv
import os
from datetime import datetime, timedelta

# Создаем директорию для тестовых файлов
os.makedirs("proper_csv_files", exist_ok=True)

def write_csv(filename, headers, rows):
    """Запись CSV файла"""
    with open(f"proper_csv_files/{filename}", 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    print(f"✅ Создан файл: {filename}")

def create_users_files():
    """CSV файлы для таблицы users"""
    headers = ["username", "email", "password_hash", "phone", "is_driver", "is_active"]
    
    # Успешные данные (создаем новых пользователей)
    success_data = [
        {
            "username": "csv_user1",
            "email": "csv1@example.com",
            "password_hash": "$2b$12$csvtest1",
            "phone": "+79161111111",
            "is_driver": "true",
            "is_active": "true"
        },
        {
            "username": "csv_user2",
            "email": "csv2@example.com",
            "password_hash": "$2b$12$csvtest2",
            "phone": "+79162222222",
            "is_driver": "false",
            "is_active": "true"
        },
        {
            "username": "csv_user3",
            "email": "csv3@example.com",
            "password_hash": "$2b$12$csvtest3",
            "phone": "+79163333333",
            "is_driver": "true",
            "is_active": "true"
        }
    ]
    
    # Данные с ошибками (оставляем как есть)
    error_data = [
        {
            "username": "",
            "email": "invalid_email",
            "password_hash": "",
            "phone": "не номер",
            "is_driver": "maybe",
            "is_active": "true"
        }
    ]
    
    write_csv("users_success.csv", headers, success_data)
    write_csv("users_errors.csv", headers, error_data)

def create_cars_files():
    """CSV файлы для таблицы cars - используем существующих пользователей"""
    headers = ["user_id", "make", "model", "year", "license_plate", "color", "capacity", "comfort_level", "is_active"]
    
    # Успешные данные - используем существующих пользователей (ID 1, 2, 3)
    success_data = [
        {
            "user_id": "1",  # Существующий пользователь
            "make": "Toyota",
            "model": "Camry",
            "year": "2020",
            "license_plate": "CSV001",
            "color": "Black",
            "capacity": "5",
            "comfort_level": "comfort",
            "is_active": "true"
        },
        {
            "user_id": "2",
            "make": "Honda",
            "model": "Accord",
            "year": "2021",
            "license_plate": "CSV002",
            "color": "White",
            "capacity": "4",
            "comfort_level": "economy",
            "is_active": "true"
        }
    ]
    
    # Данные с ошибками
    error_data = [
        {
            "user_id": "9999",
            "make": "Invalid",
            "model": "Car",
            "year": "1800",
            "license_plate": "CSV999",
            "color": "Black",
            "capacity": "20",
            "comfort_level": "invalid",
            "is_active": "true"
        }
    ]
    
    write_csv("cars_success.csv", headers, success_data)
    write_csv("cars_errors.csv", headers, error_data)

def create_addresses_files():
    """CSV файлы для таблицы addresses"""
    headers = ["user_id", "address_type", "country", "city", "street", "building", "apartment", "postal_code", "latitude", "longitude", "is_default"]
    
    # Успешные данные - используем существующих пользователей
    success_data = [
        {
            "user_id": "1",
            "address_type": "home",
            "country": "Россия",
            "city": "Москва",
            "street": "ул. Тестовая",
            "building": "1",
            "apartment": "10",
            "postal_code": "101001",
            "latitude": "55.7558",
            "longitude": "37.6173",
            "is_default": "true"
        },
        {
            "user_id": "2",
            "address_type": "work",
            "country": "Россия",
            "city": "Санкт-Петербург",
            "street": "ул. Примерная",
            "building": "2",
            "apartment": "20",
            "postal_code": "190001",
            "latitude": "59.9343",
            "longitude": "30.3351",
            "is_default": "false"
        }
    ]
    
    # Данные с ошибками
    error_data = [
        {
            "user_id": "9999",  # несуществующий пользователь
            "address_type": "invalid",  # неверный тип
            "country": "",  # пустая строка
            "city": "",  # пустая строка
            "street": "",  # пустая строка
            "building": "1",
            "apartment": "10",
            "postal_code": "invalid",  # неверный почтовый индекс
            "latitude": "200",  # неверная широта
            "longitude": "500",  # неверная долгота
            "is_default": "maybe"  # не булево значение
        }
    ]
    
    write_csv("addresses_success.csv", headers, success_data)
    write_csv("addresses_errors.csv", headers, error_data)

def create_trips_files():
    """CSV файлы для таблицы trips"""
    # ВСЕ обязательные поля для trips
    headers = [
        "driver_id", "car_id", "start_address_id", "end_address_id",
        "departure_time", "estimated_arrival_time", "price_per_seat",
        "available_seats", "total_seats", "trip_status", "description", "rules"
    ]
    
    # Будущее время для поездок
    future_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
    future_arrival = (datetime.now() + timedelta(days=7, hours=4)).strftime("%Y-%m-%d %H:%M:%S")
    
    # Успешные данные - используем существующие ID
    success_data = [
        {
            "driver_id": "1",  # Существующий водитель
            "car_id": "1",     # Существующая машина
            "start_address_id": "1",  # Существующий адрес
            "end_address_id": "2",    # Другой существующий адрес
            "departure_time": future_date,
            "estimated_arrival_time": future_arrival,
            "price_per_seat": "1500.50",
            "available_seats": "4",
            "total_seats": "4",
            "trip_status": "scheduled",
            "description": "Тестовая поездка Москва - СПб",
            "rules": "Не курить"
        }
    ]
    
    # Данные с ошибками
    error_data = [
        {
            "driver_id": "9999",
            "car_id": "9999",
            "start_address_id": "1",
            "end_address_id": "1",
            "departure_time": "не дата",
            "estimated_arrival_time": future_arrival,
            "price_per_seat": "-100",
            "available_seats": "20",
            "total_seats": "20",
            "trip_status": "invalid",
            "description": "Тест",
            "rules": ""
        }
    ]
    
    write_csv("trips_success.csv", headers, success_data)
    write_csv("trips_errors.csv", headers, error_data)

def create_bookings_files():
    """CSV файлы для таблицы bookings"""
    headers = ["trip_id", "passenger_id", "seats_booked", "total_price", "booking_status", "special_requests"]
    
    # Успешные данные - ждем пока создадим поездку
    success_data = [
        {
            "trip_id": "1",  # Будет создана после загрузки trips_success.csv
            "passenger_id": "2",  # Существующий пассажир (не водитель)
            "seats_booked": "2",
            "total_price": "3001.00",
            "booking_status": "confirmed",
            "special_requests": "С детским креслом"
        }
    ]
    
    # Данные с ошибками
    error_data = [
        {
            "trip_id": "9999",
            "passenger_id": "9999",
            "seats_booked": "20",
            "total_price": "-500",
            "booking_status": "invalid_status",
            "special_requests": ""
        }
    ]
    
    write_csv("bookings_success.csv", headers, success_data)
    write_csv("bookings_errors.csv", headers, error_data)

def create_payments_files():
    """CSV файлы для таблицы payments"""
    headers = ["booking_id", "amount", "payment_method", "payment_status", "transaction_id", "payer_id", "recipient_id"]
    
    # Успешные данные - ждем создание бронирования
    success_data = [
        {
            "booking_id": "1",  # Будет создано после загрузки bookings_success.csv
            "amount": "3001.00",
            "payment_method": "card",
            "payment_status": "completed",
            "transaction_id": "TRXCSV001",
            "payer_id": "2",  # Пассажир
            "recipient_id": "1"  # Водитель
        }
    ]
    
    # Данные с ошибками
    error_data = [
        {
            "booking_id": "9999",  # несуществующее бронирование
            "amount": "-100",  # отрицательная сумма
            "payment_method": "invalid",  # неверный метод оплаты
            "payment_status": "invalid_status",
            "transaction_id": "TRXCSV999",
            "payer_id": "9999",  # несуществующий пользователь
            "recipient_id": "9999"  # несуществующий пользователь
        }
    ]
    
    write_csv("payments_success.csv", headers, success_data)
    write_csv("payments_errors.csv", headers, error_data)

def create_reviews_files():
    """CSV файлы для таблицы reviews"""
    headers = ["trip_id", "reviewer_id", "reviewed_user_id", "role", "rating", "comment", "is_anonymous"]
    
    # Успешные данные
    success_data = [
        {
            "trip_id": "1",  # Существующая поездка
            "reviewer_id": "2",  # Пассажир
            "reviewed_user_id": "1",  # Водитель
            "role": "driver",
            "rating": "5",
            "comment": "Отличная тестовая поездка!",
            "is_anonymous": "false"
        }
    ]
    
    # Данные с ошибками
    error_data = [
        {
            "trip_id": "9999",  # несуществующая поездка
            "reviewer_id": "9999",  # несуществующий пользователь
            "reviewed_user_id": "9999",  # несуществующий пользователь
            "role": "invalid_role",  # неверная роль
            "rating": "10",  # неверный рейтинг (больше 5)
            "comment": "Тест",
            "is_anonymous": "maybe"  # не булево значение
        }
    ]
    
    write_csv("reviews_success.csv", headers, success_data)
    write_csv("reviews_errors.csv", headers, error_data)

def create_load_script():
    """Создание скрипта для пошаговой загрузки"""
    script_content = '''#!/usr/bin/env python3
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
    
    print(f"\n📤 Загрузка: {table_name} -> {filename}")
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
                print(f"\n❌ Ошибки:")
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
    
    print("\n📋 ПОШАГОВАЯ ЗАГРУЗКА В ПРАВИЛЬНОМ ПОРЯДКЕ:")
    print("=" * 60)
    
    # 1. Загружаем пользователей
    print("\n1. 🧑 Загрузка пользователей...")
    if not load_file("users", "users_success.csv", expected_success=3):
        print("❌ Остановка: не удалось загрузить пользователей")
        return
    
    # 2. Загружаем машины
    print("\n2. 🚗 Загрузка машин...")
    if not load_file("cars", "cars_success.csv", expected_success=2):
        print("⚠️  Продолжаем, но могут быть проблемы с foreign keys")
    
    # 3. Загружаем адреса
    print("\n3. 🏠 Загрузка адресов...")
    if not load_file("addresses", "addresses_success.csv", expected_success=2):
        print("⚠️  Продолжаем, но могут быть проблемы с foreign keys")
    
    # 4. Загружаем поездки
    print("\n4. 🚕 Загрузка поездок...")
    if not load_file("trips", "trips_success.csv", expected_success=1):
        print("❌ Остановка: не удалось загрузить поездки")
        return
    
    # 5. Загружаем бронирования
    print("\n5. 📅 Загрузка бронирований...")
    if not load_file("bookings", "bookings_success.csv", expected_success=1):
        print("⚠️  Не удалось загрузить бронирования, но продолжаем")
    
    # 6. Загружаем платежи
    print("\n6. 💰 Загрузка платежей...")
    if not load_file("payments", "payments_success.csv", expected_success=1):
        print("⚠️  Не удалось загрузить платежи, но продолжаем")
    
    # 7. Загружаем отзывы
    print("\n7. ⭐ Загрузка отзывов...")
    if not load_file("reviews", "reviews_success.csv", expected_success=1):
        print("⚠️  Не удалось загрузить отзывы")
    
    print("\n" + "=" * 60)
    print("✅ ОСНОВНАЯ ЗАГРУЗКА ЗАВЕРШЕНА")
    print("=" * 60)
    
    # Тестирование ошибок
    test_errors = input("\n🧪 Протестировать загрузку с ошибками? (y/n): ").strip().lower()
    if test_errors == 'y':
        print("\n" + "=" * 60)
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
            print(f"\n🔴 Тест ошибок для {table}:")
            load_file(table, filename, expected_success=0)
    
    print("\n" + "=" * 60)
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
    
    print("\n" + "=" * 60)
    print("🎉 ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("=" * 60)
    
    print("\n📋 КОМАНДЫ ДЛЯ ПРОВЕРКИ:")
    print('  curl "http://localhost:8000/api/users/?skip=0&limit=10"')
    print('  curl "http://localhost:8000/api/cars/?skip=0&limit=10"')
    print('  curl "http://localhost:8000/api/trips/?skip=0&limit=10"')
    print('  curl "http://localhost:8000/api/import-errors/"')
    print('\n🌐 Swagger UI: http://localhost:8000/api/docs')

if __name__ == "__main__":
    main()
'''
    
    with open("proper_csv_files/load_step_by_step.py", 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    os.chmod("proper_csv_files/load_step_by_step.py", 0o755)
    print("✅ Создан скрипт загрузки: load_step_by_step.py")

def main():
    """Основная функция"""
    print("📁 СОЗДАНИЕ ИСПРАВЛЕННЫХ CSV ФАЙЛОВ")
    print("=" * 60)
    
    # Создаем файлы для всех таблиц
    create_users_files()
    create_cars_files()
    create_addresses_files()
    create_trips_files()
    create_bookings_files()
    create_payments_files()
    create_reviews_files()
    
    # Создаем скрипт загрузки
    create_load_script()
    
    print("\n" + "=" * 60)
    print("✅ ВСЕ ФАЙЛЫ СОЗДАНЫ В ПАПКЕ proper_csv_files/")
    print("\n📋 Список файлов:")
    for file in os.listdir("proper_csv_files"):
        print(f"  • {file}")
    
    print("\n🚀 Для запуска загрузки:")
    print("   1. Убедитесь, что сервер запущен: docker-compose up")
    print("   2. Запустите скрипт: python3 proper_csv_files/load_step_by_step.py")
    print("\n📌 Файлы используют существующие ID (1, 2, 3) для ссылок")
    print("   Если эти ID не существуют, используйте реальные ID из вашей базы")
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()