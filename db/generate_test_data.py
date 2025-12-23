#!/usr/bin/env python3
import os
import sys
import logging
import random
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Tuple, Set
import csv
import json
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from sqlalchemy import text, func, distinct
from dotenv import load_dotenv

from app.database import SessionLocal, engine
from app.models import User, UserProfile, Car, Address, Trip, Booking, Payment, Review

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Конфигурация данных для генерации (полный объем)
CONFIG = {
    "users": {
        "total": 800,
        "drivers_percent": 0.4,
        "active_percent": 0.95,
    },
    "cars": {
        "per_driver_min": 1,
        "per_driver_max": 2,
    },
    "addresses": {
        "per_user_min": 2,
        "per_user_max": 4,
    },
    "trips": {
        "total": 1200,
        "per_driver_min": 5,
        "per_driver_max": 20,
    },
    "bookings": {
        "per_trip_min": 1,
        "per_trip_max": 7,
        "status_distribution": {
            "confirmed": 0.7,
            "pending": 0.1,
            "cancelled": 0.15,
            "completed": 0.05,
        }
    },
    "payments": {
        "per_booking": 0.9,
    },
    "reviews": {
        "per_completed_trip_min": 1,
        "per_completed_trip_max": 5,
    }
}

# Списки данных для реалистичности
RUSSIAN_CITIES = [
    ("Москва", 55.7558, 37.6173),
    ("Санкт-Петербург", 59.9343, 30.3351),
    ("Казань", 55.7961, 49.1064),
    ("Нижний Новгород", 56.3269, 44.0059),
    ("Екатеринбург", 56.8389, 60.6057),
    ("Новосибирск", 55.0084, 82.9357),
    ("Самара", 53.1959, 50.1002),
    ("Омск", 54.9893, 73.3682),
    ("Челябинск", 55.1600, 61.4000),
    ("Ростов-на-Дону", 47.2224, 39.7189),
    ("Уфа", 54.7348, 55.9578),
    ("Воронеж", 51.6615, 39.2003),
    ("Волгоград", 48.7194, 44.5018),
    ("Пермь", 58.0105, 56.2502),
    ("Красноярск", 56.0153, 92.8932),
]

CAR_BRANDS = [
    ("Toyota", ["Camry", "Corolla", "RAV4", "Land Cruiser", "Highlander"]),
    ("BMW", ["X5", "X3", "5 Series", "3 Series", "7 Series"]),
    ("Mercedes", ["E-Class", "C-Class", "S-Class", "GLE", "GLC"]),
    ("Hyundai", ["Solaris", "Creta", "Tucson", "Santa Fe", "Sonata"]),
    ("Kia", ["Rio", "Optima", "Sorento", "Sportage", "Cerato"]),
    ("Lada", ["Vesta", "Granta", "XRAY", "Niva", "Largus"]),
    ("Skoda", ["Octavia", "Kodiaq", "Superb", "Rapid", "Karoq"]),
    ("Volkswagen", ["Polo", "Tiguan", "Passat", "Golf", "Touareg"]),
    ("Nissan", ["Qashqai", "X-Trail", "Murano", "Teana", "Almera"]),
    ("Mitsubishi", ["Outlander", "Pajero", "Lancer", "ASX", "Eclipse Cross"]),
    ("Ford", ["Focus", "Kuga", "Mondeo", "Explorer", "Escape"]),
    ("Renault", ["Logan", "Duster", "Kaptur", "Sandero", "Arkana"]),
    ("Chevrolet", ["Niva", "Cruze", "Malibu", "Tahoe", "Traverse"]),
]

STREETS = [
    "Ленина", "Пушкина", "Гагарина", "Советская", "Мира", 
    "Лесная", "Центральная", "Молодежная", "Школьная", "Садовая",
    "Новая", "Набережная", "Строителей", "Победы", "Кирова",
    "Горького", "Чехова", "Толстого", "Достоевского", "Гоголя"
]

FIRST_NAMES = [
    "Иван", "Александр", "Сергей", "Дмитрий", "Алексей", "Андрей", "Михаил",
    "Евгений", "Максим", "Владимир", "Анна", "Елена", "Ольга", "Наталья",
    "Мария", "Светлана", "Ирина", "Татьяна", "Екатерина", "Юлия"
]

LAST_NAMES = [
    "Иванов", "Петров", "Сидоров", "Смирнов", "Кузнецов", "Попов", "Васильев",
    "Морозов", "Новиков", "Федоров", "Волков", "Алексеев", "Лебедев", "Семенов",
    "Егоров", "Павлов", "Козлов", "Степанов", "Николаев", "Орлов"
]

# Глобальный набор для уникальных номеров
_generated_plates = set()

def generate_unique_license_plate():
    """Генерация уникального российского номерного знака"""
    letters = "АВЕКМНОРСТУХ"  # Русские буквы, используемые в номерах
    regions = list(range(1, 200))  # Регионы 01-199
    
    attempts = 0
    while attempts < 1000:
        # Формат: буква + 3 цифры + 2 буквы + регион
        plate = (f"{random.choice(letters)}"
                f"{random.randint(100, 999):03d}"
                f"{random.choice(letters)}{random.choice(letters)}"
                f"{random.choice(regions):03d}")
        
        if plate not in _generated_plates:
            _generated_plates.add(plate)
            return plate
        attempts += 1
    
    # Если не удалось сгенерировать уникальный номер, используем UUID
    return f"RUS-{uuid.uuid4().hex[:8].upper()}"

def generate_phone_number():
    """Генерация российского номера телефона"""
    operators = ["916", "925", "903", "905", "999", "977", "901", "987", "926", "967"]
    return f"+7{random.choice(operators)}{random.randint(1000000, 9999999)}"

def fix_database_constraints(db: Session):
    """Исправление ограничений базы данных для корректной работы"""
    logger.info("Исправление ограничений базы данных...")
    
    try:
        # 1. Исправляем ограничение available_seats в таблице trips
        db.execute(text("""
            ALTER TABLE trips 
            DROP CONSTRAINT IF EXISTS trips_available_seats_check;
        """))
        
        db.execute(text("""
            ALTER TABLE trips 
            ADD CONSTRAINT trips_available_seats_check 
            CHECK (available_seats >= 0 AND available_seats <= 8);
        """))
        
        logger.info("✅ Исправлено ограничение available_seats в таблице trips")
        
        # 2. Отключаем триггеры временно для массовой вставки
        db.execute(text("""
            ALTER TABLE bookings DISABLE TRIGGER ALL;
            ALTER TABLE trips DISABLE TRIGGER ALL;
        """))
        
        logger.info("✅ Триггеры временно отключены для массовой вставки")
        
        db.commit()
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка при исправлении ограничений: {e}")
        db.rollback()
        return False

def restore_database_triggers(db: Session):
    """Восстановление триггеров после массовой вставки"""
    logger.info("Восстановление триггеров...")
    
    try:
        db.execute(text("""
            ALTER TABLE bookings ENABLE TRIGGER ALL;
            ALTER TABLE trips ENABLE TRIGGER ALL;
        """))
        
        logger.info("✅ Триггеры восстановлены")
        db.commit()
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка при восстановлении триггеров: {e}")
        db.rollback()
        return False

def generate_users(db: Session, count: int) -> List[User]:
    """Генерация пользователей"""
    logger.info(f"Генерация {count} пользователей...")
    
    users = []
    num_drivers = int(count * CONFIG["users"]["drivers_percent"])
    
    for i in range(count):
        is_driver = i < num_drivers
        user = User(
            username=f"user{i+1:04d}",
            email=f"user{i+1:04d}@car-pooling.ru",
            password_hash=f"$2b$12${uuid.uuid4().hex[:16]}",  # Более безопасный хеш
            phone=generate_phone_number(),
            is_driver=is_driver,
            is_active=random.random() < CONFIG["users"]["active_percent"],
        )
        db.add(user)
        users.append(user)
    
    db.commit()
    logger.info(f"Создано {len(users)} пользователей ({num_drivers} водителей)")
    return users

def generate_user_profiles(db: Session, users: List[User]):
    """Генерация профилей пользователей"""
    logger.info("Генерация профилей пользователей...")
    
    for user in users:
        profile = UserProfile(
            user_id=user.user_id,
            first_name=random.choice(FIRST_NAMES),
            last_name=random.choice(LAST_NAMES),
            date_of_birth=datetime(1980 + random.randint(0, 25), 
                                   random.randint(1, 12), 
                                   random.randint(1, 28)),
            bio=f"Люблю путешествовать на автомобиле. {random.choice(['Общительный', 'Спокойный', 'Активный', 'Ответственный'])} водитель/пассажир.",
            rating=Decimal(random.uniform(3.5, 5.0)).quantize(Decimal('0.01')),
            total_trips=random.randint(0, 50),
        )
        db.add(profile)
    
    db.commit()
    logger.info(f"Создано {len(users)} профилей")

def generate_cars(db: Session, drivers: List[User]) -> List[Car]:
    """Генерация автомобилей"""
    logger.info("Генерация автомобилей...")
    
    cars = []
    
    # Используем отдельные сессии для каждой машины
    for driver in drivers:
        num_cars = random.randint(CONFIG["cars"]["per_driver_min"], 
                                  CONFIG["cars"]["per_driver_max"])
        
        for _ in range(num_cars):
            brand, models = random.choice(CAR_BRANDS)
            model = random.choice(models)
            
            car = Car(
                user_id=driver.user_id,
                make=brand,
                model=model,
                year=random.randint(2015, 2024),
                license_plate=generate_unique_license_plate(),
                color=random.choice(["Черный", "Белый", "Серебристый", "Серый", "Синий", "Красный"]),
                capacity=random.choice([3, 4, 5, 6]),
                comfort_level=random.choice(["economy", "comfort", "business"]),
                is_active=random.random() > 0.1,  # 90% активны
            )
            db.add(car)
            cars.append(car)
        
        # Коммитим после каждого водителя
        if len(cars) % 50 == 0:
            db.commit()
            logger.info(f"Создано {len(cars)} автомобилей...")
    
    db.commit()
    logger.info(f"Создано {len(cars)} автомобилей")
    return cars

def generate_addresses(db: Session, users: List[User]) -> List[Address]:
    """Генерация адресов"""
    logger.info("Генерация адресов...")
    
    addresses = []
    for i, user in enumerate(users):
        num_addresses = random.randint(CONFIG["addresses"]["per_user_min"], 
                                       CONFIG["addresses"]["per_user_max"])
        
        for j in range(num_addresses):
            city, base_lat, base_lon = random.choice(RUSSIAN_CITIES)
            
            address = Address(
                user_id=user.user_id,
                address_type=random.choice(["home", "work", "frequent", "other"]),
                country="Россия",
                city=city,
                street=f"ул. {random.choice(STREETS)}",
                building=str(random.randint(1, 150)),
                apartment=str(random.randint(1, 300)) if random.random() > 0.3 else None,
                postal_code=f"{random.randint(100000, 199999)}",
                latitude=Decimal(base_lat + random.uniform(-0.2, 0.2)).quantize(Decimal('0.000001')),
                longitude=Decimal(base_lon + random.uniform(-0.2, 0.2)).quantize(Decimal('0.000001')),
                is_default=(j == 0),
            )
            db.add(address)
            addresses.append(address)
        
        # Коммитим каждые 100 пользователей
        if i % 100 == 0:
            db.commit()
            logger.info(f"Создано адресов для {i+1} пользователей...")
    
    db.commit()
    logger.info(f"Создано {len(addresses)} адресов")
    return addresses

def generate_trips(db: Session, drivers: List[User], cars: List[Car], addresses: List[Address]) -> List[Trip]:
    """Генерация поездок"""
    logger.info("Генерация поездок...")
    
    trips = []
    # Группируем машины по водителям
    driver_cars = {}
    for car in cars:
        if car.user_id not in driver_cars:
            driver_cars[car.user_id] = []
        driver_cars[car.user_id].append(car)
    
    # Собираем адреса по городам
    addresses_by_city = {}
    for addr in addresses:
        if addr.city not in addresses_by_city:
            addresses_by_city[addr.city] = []
        addresses_by_city[addr.city].append(addr)
    
    # Создаем маршруты между городами
    city_pairs = []
    cities = list(addresses_by_city.keys())
    for i in range(len(cities)):
        for j in range(i+1, len(cities)):
            if random.random() > 0.7:  # 30% городов связаны маршрутами
                city_pairs.append((cities[i], cities[j]))
    
    for i in range(CONFIG["trips"]["total"]):
        driver = random.choice(drivers)
        
        # Проверяем, есть ли у водителя машины
        if driver.user_id not in driver_cars or not driver_cars[driver.user_id]:
            continue
        
        car = random.choice(driver_cars[driver.user_id])
        
        # Выбираем маршрут
        if city_pairs and random.random() > 0.3:
            start_city, end_city = random.choice(city_pairs)
        else:
            # Внутригородская поездка
            city = random.choice(cities)
            start_city = end_city = city
        
        start_address = random.choice(addresses_by_city[start_city])
        end_address = random.choice([a for a in addresses_by_city[end_city] 
                                    if a.address_id != start_address.address_id])
        
        # Генерируем время
        days_offset = random.randint(-60, 60)
        departure_time = datetime.now() + timedelta(days=days_offset, 
                                                   hours=random.randint(6, 22))
        
        # Определяем статус
        now = datetime.now()
        if departure_time < now - timedelta(hours=2):
            status = "completed" if random.random() > 0.2 else "cancelled"
        elif departure_time > now + timedelta(hours=1):
            status = "scheduled"
        else:
            status = "active" if random.random() > 0.5 else "scheduled"
        
        # Генерируем цену
        base_price = random.randint(300, 2000)
        if car.comfort_level == "business":
            base_price = int(base_price * 1.5)
        elif car.comfort_level == "luxury":
            base_price = base_price * 2
        elif car.comfort_level == "economy":
            base_price = int(base_price * 0.8)
        
        trip = Trip(
            driver_id=driver.user_id,
            car_id=car.car_id,
            start_address_id=start_address.address_id,
            end_address_id=end_address.address_id,
            departure_time=departure_time,
            estimated_arrival_time=departure_time + timedelta(
                hours=random.randint(1, 8),
                minutes=random.randint(0, 59)
            ),
            price_per_seat=Decimal(base_price),
            available_seats=car.capacity,
            total_seats=car.capacity,
            trip_status=status,
            description=f"Поездка из {start_address.city} в {end_address.city}",
            rules=random.choice(["Не курить", "Можно с животными", "Багаж ограничен", "Тихая поездка", "Можно с детьми"]),
        )
        db.add(trip)
        trips.append(trip)
        
        # Коммитим каждые 100 записей
        if len(trips) % 100 == 0:
            db.commit()
            logger.info(f"Создано {len(trips)} поездок...")
    
    db.commit()
    logger.info(f"Создано {len(trips)} поездок")
    return trips

def generate_bookings(db: Session, trips: List[Trip], passengers: List[User]) -> List[Booking]:
    """Генерация бронирований"""
    logger.info("Генерация бронирований...")
    
    bookings = []
    
    # Группируем поездки по статусам
    scheduled_trips = [t for t in trips if t.trip_status == "scheduled"]
    active_trips = [t for t in trips if t.trip_status == "active"]
    completed_trips = [t for t in trips if t.trip_status == "completed"]
    
    # Для каждой поездки создаем бронирования
    all_trips = scheduled_trips + active_trips + completed_trips
    
    for trip in all_trips:
        if trip.trip_status == "cancelled":
            continue
            
        # Сколько мест доступно для бронирования
        available_for_booking = min(
            random.randint(CONFIG["bookings"]["per_trip_min"], CONFIG["bookings"]["per_trip_max"]),
            trip.available_seats
        )
        
        if available_for_booking <= 0:
            continue
        
        # Выбираем случайных пассажиров
        selected_passengers = random.sample(passengers, min(available_for_booking, len(passengers)))
        
        for passenger in selected_passengers:
            if passenger.user_id == trip.driver_id:
                continue
                
            # Определяем статус бронирования
            status_rand = random.random()
            cumulative = 0
            for status, prob in CONFIG["bookings"]["status_distribution"].items():
                cumulative += prob
                if status_rand <= cumulative:
                    booking_status = status
                    break
            
            # Если поездка завершена, бронирование должно быть завершено
            if trip.trip_status == "completed" and booking_status in ["confirmed", "pending"]:
                booking_status = "completed"
            
            booking = Booking(
                trip_id=trip.trip_id,
                passenger_id=passenger.user_id,
                seats_booked=1,
                total_price=trip.price_per_seat * 1,
                booking_status=booking_status,
                special_requests=random.choice([None, "С багажом", "Тихая поездка", "Можно музыку", "С детским креслом"]),
                booked_at=trip.departure_time - timedelta(days=random.randint(1, 14)),
            )
            
            if booking_status == "cancelled":
                booking.cancelled_at = booking.booked_at + timedelta(hours=random.randint(1, 24))
            
            db.add(booking)
            bookings.append(booking)
            
            # Ручное обновление available_seats (триггеры отключены)
            if booking_status in ["confirmed", "completed"]:
                trip.available_seats -= 1
            
            # Проверяем, чтобы available_seats не стало отрицательным
            if trip.available_seats < 0:
                trip.available_seats = 0
        
        # Коммитим каждые 500 записей
        if len(bookings) % 500 == 0:
            db.commit()
            logger.info(f"Создано {len(bookings)} бронирований...")
    
    db.commit()
    logger.info(f"Создано {len(bookings)} бронирований")
    return bookings

def generate_payments(db: Session, bookings: List[Booking]) -> List[Payment]:
    """Генерация платежей"""
    logger.info("Генерация платежей...")
    
    payments = []
    payment_methods = ["card", "cash", "bank_transfer", "digital_wallet"]
    
    for booking in bookings:
        if booking.booking_status in ["confirmed", "completed"] and random.random() < CONFIG["payments"]["per_booking"]:
            # Получаем информацию о поездке
            trip = db.query(Trip).filter(Trip.trip_id == booking.trip_id).first()
            if not trip:
                continue
            
            payment = Payment(
                booking_id=booking.booking_id,
                amount=booking.total_price,
                payment_method=random.choice(payment_methods),
                payment_status="completed" if booking.booking_status == "completed" else random.choice(["completed", "processing"]),
                transaction_id=f"TRX{uuid.uuid4().hex[:16].upper()}",
                payer_id=booking.passenger_id,
                recipient_id=trip.driver_id,
                paid_at=booking.booked_at + timedelta(minutes=random.randint(5, 120)),
            )
            db.add(payment)
            payments.append(payment)
    
    db.commit()
    logger.info(f"Создано {len(payments)} платежей")
    return payments

def generate_reviews(db: Session, trips: List[Trip], bookings: List[Booking]) -> List[Review]:
    """Генерация отзывов"""
    logger.info("Генерация отзывов...")
    
    reviews = []
    completed_trips = [t for t in trips if t.trip_status == "completed"]
    
    for trip in completed_trips:
        # Находим бронирования для этой поездки
        trip_bookings = [b for b in bookings if b.trip_id == trip.trip_id 
                        and b.booking_status == "completed"]
        
        if not trip_bookings:
            continue
        
        # Генерируем отзывы для этой поездки
        num_reviews = random.randint(CONFIG["reviews"]["per_completed_trip_min"],
                                    min(CONFIG["reviews"]["per_completed_trip_max"], len(trip_bookings)))
        
        reviewed_bookings = random.sample(trip_bookings, min(num_reviews, len(trip_bookings)))
        
        for booking in reviewed_bookings:
            # Пассажир оценивает водителя
            driver_review = Review(
                trip_id=trip.trip_id,
                reviewer_id=booking.passenger_id,
                reviewed_user_id=trip.driver_id,
                role="driver",
                rating=random.choices([4, 5, 3, 2], weights=[0.6, 0.3, 0.08, 0.02])[0],
                comment=random.choice([
                    "Отличная поездка, все вовремя!",
                    "Комфортный автомобиль, вежливый водитель",
                    "Приятный собеседник в дороге",
                    "Все хорошо, рекомендую",
                    "Пунктуальный водитель, чистая машина",
                ]),
                is_anonymous=random.random() > 0.8,
            )
            db.add(driver_review)
            reviews.append(driver_review)
            
            # Водитель оценивает пассажира
            if random.random() > 0.6:
                passenger_review = Review(
                    trip_id=trip.trip_id,
                    reviewer_id=trip.driver_id,
                    reviewed_user_id=booking.passenger_id,
                    role="passenger",
                    rating=random.choices([5, 4, 3], weights=[0.7, 0.25, 0.05])[0],
                    comment=random.choice([
                        "Вежливый пассажир",
                        "Все хорошо, без нареканий",
                        "Приятный собеседник",
                        "Опрятный и пунктуальный",
                    ]),
                    is_anonymous=False,
                )
                db.add(passenger_review)
                reviews.append(passenger_review)
    
    db.commit()
    logger.info(f"Создано {len(reviews)} отзывов")
    return reviews

def verify_data_counts(db: Session) -> Dict[str, int]:
    """Проверка количества записей в таблицах"""
    counts = {
        "users": db.query(User).count(),
        "user_profiles": db.query(UserProfile).count(),
        "cars": db.query(Car).count(),
        "addresses": db.query(Address).count(),
        "trips": db.query(Trip).count(),
        "bookings": db.query(Booking).count(),
        "payments": db.query(Payment).count(),
        "reviews": db.query(Review).count(),
    }
    
    return counts

def generate_final_data():
    """Основная функция генерации данных"""
    db = SessionLocal()
    
    try:
        print("=" * 80)
        print("ГЕНЕРАЦИЯ ТЕСТОВЫХ ДАННЫХ ДЛЯ СИСТЕМЫ СОВМЕСТНЫХ ПОЕЗДОК")
        print("=" * 80)
        
        # Очистка глобального набора номеров
        global _generated_plates
        _generated_plates.clear()
        
        # 1. Исправление ограничений базы данных
        print("\n1. Исправление ограничений базы данных...")
        if not fix_database_constraints(db):
            print("❌ Не удалось исправить ограничения")
            return False
        
        # 2. Очистка таблиц
        print("\n2. Очистка таблиц...")
        try:
            # Отключаем триггеры для очистки
            db.execute(text("SET session_replication_role = 'replica';"))
            
            tables = [
                "reviews", "payments", "bookings", "trips",
                "addresses", "cars", "user_profiles", "users",
                "audit_log", "import_errors"
            ]
            
            for table in tables:
                try:
                    db.execute(text(f"DELETE FROM {table};"))
                    print(f"  ✅ Очищена таблица: {table}")
                except Exception as e:
                    print(f"  ⚠️  Ошибка очистки {table}: {str(e)[:50]}")
            
            db.execute(text("SET session_replication_role = 'origin';"))
            db.commit()
            print("✅ Все таблицы очищены")
        except Exception as e:
            print(f"⚠️  Ошибка при очистке: {e}")
            db.rollback()
        
        # 3. Генерация пользователей
        print("\n3. Генерация пользователей...")
        users = generate_users(db, CONFIG["users"]["total"])
        drivers = [u for u in users if u.is_driver]
        passengers = [u for u in users if not u.is_driver]
        
        print(f"  Создано: {len(users)} пользователей")
        print(f"  Из них: {len(drivers)} водителей, {len(passengers)} пассажиров")
        
        # 4. Генерация профилей
        print("\n4. Генерация профилей...")
        generate_user_profiles(db, users)
        
        # 5. Генерация машин
        print("\n5. Генерация машин...")
        cars = generate_cars(db, drivers)
        print(f"  Создано: {len(cars)} автомобилей")
        
        # 6. Генерация адресов
        print("\n6. Генерация адресов...")
        addresses = generate_addresses(db, users)
        print(f"  Создано: {len(addresses)} адресов")
        
        # 7. Генерация поездок
        print("\n7. Генерация поездок...")
        trips = generate_trips(db, drivers, cars, addresses)
        print(f"  Создано: {len(trips)} поездок")
        
        # 8. Генерация бронирований
        print("\n8. Генерация бронирований...")
        bookings = generate_bookings(db, trips, passengers)
        print(f"  Создано: {len(bookings)} бронирований")
        
        # 9. Генерация платежей
        print("\n9. Генерация платежей...")
        payments = generate_payments(db, bookings)
        print(f"  Создано: {len(payments)} платежей")
        
        # 10. Генерация отзывов
        print("\n10. Генерация отзывов...")
        reviews = generate_reviews(db, trips, bookings)
        print(f"  Создано: {len(reviews)} отзывов")
        
        # 11. Восстановление триггеров
        print("\n11. Восстановление триггеров...")
        restore_database_triggers(db)
        
        # 12. Проверка данных
        print("\n12. Проверка сгенерированных данных...")
        counts = verify_data_counts(db)
        
        print("\n" + "=" * 80)
        print("ОТЧЕТ О СОЗДАННЫХ ДАННЫХ:")
        print("=" * 80)
        
        for table, count in counts.items():
            print(f"{table:20} : {count:>6} записей")
        
        # Дополнительная статистика
        print("\n" + "=" * 80)
        print("ДОПОЛНИТЕЛЬНАЯ СТАТИСТИКА:")
        print("=" * 80)
        
        # Статусы поездок
        trip_statuses = db.execute(
            text("SELECT trip_status, COUNT(*) FROM trips GROUP BY trip_status ORDER BY COUNT(*) DESC")
        ).fetchall()
        for status, count in trip_statuses:
            print(f"  Поездок со статусом '{status}': {count}")
        
        # Статусы бронирований
        booking_statuses = db.execute(
            text("SELECT booking_status, COUNT(*) FROM bookings GROUP BY booking_status ORDER BY COUNT(*) DESC")
        ).fetchall()
        for status, count in booking_statuses:
            print(f"  Бронирований со статусом '{status}': {count}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ОШИБКА ПРИ ГЕНЕРАЦИИ ДАННЫХ: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        return False
        
    finally:
        db.close()

if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("🚗 СИСТЕМА СОВМЕСТНЫХ ПОЕЗДОК - ГЕНЕРАТОР ТЕСТОВЫХ ДАННЫХ")
    print("=" * 80)
    print("Конфигурация (полный объем):")
    for section, params in CONFIG.items():
        print(f"  {section}:")
        if isinstance(params, dict):
            for key, value in params.items():
                print(f"    - {key}: {value}")
        else:
            print(f"    - {params}")
    print("\nОжидаемые объемы данных:")
    print(f"  • Пользователей: ~{CONFIG['users']['total']}")
    print(f"  • Поездок: ~{CONFIG['trips']['total']}")
    print(f"  • Бронирований: ~{CONFIG['trips']['total'] * CONFIG['bookings']['per_trip_max'] // 2}")
    print("=" * 80)
    
    confirm = input("\nНачать генерацию данных? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Отменено.")
        sys.exit(0)
    
    if generate_final_data():
        print("\n📊 ДЛЯ ДЕМОНСТРАЦИИ НА ЗАЩИТЕ:")
        print("\n1. Проверьте данные через команды:")
        print("   docker-compose exec postgres psql -U carpooldb_user -d carpooldb -c \"SELECT COUNT(*) FROM trips;\"")
        print("   docker-compose exec postgres psql -U carpooldb_user -d carpooldb -c \"SELECT COUNT(*) FROM bookings;\"")
        print("   docker-compose exec postgres psql -U carpooldb_user -d carpooldb -c \"SELECT * FROM user_statistics LIMIT 5;\"")
        
        print("\n2. Проверьте Swagger UI для CRUD операций:")
        print("   http://localhost:8000/api/docs")
        
        print("\n3. Для демонстрации сложных запросов:")
        print("   docker-compose exec postgres psql -U carpooldb_user -d carpooldb -c \"\\dv\"")
        print("   docker-compose exec postgres psql -U carpooldb_user -d carpooldb -c \"SELECT * FROM trip_analytics WHERE occupancy_rate > 50 LIMIT 10;\"")
        
        print("\n4. Для демонстрации оптимизации:")
        print("   docker-compose exec postgres psql -U carpooldb_user -d carpooldb -c \"EXPLAIN ANALYZE SELECT * FROM trips WHERE departure_time > NOW() AND available_seats > 0;\"")
        
        sys.exit(0)
    else:
        print("\n❌ Не удалось сгенерировать данные")
        sys.exit(1)