from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List, Optional
from datetime import datetime, timedelta
import logging

from app.database import get_db
from app.models.trip import Trip
from app.models.user import User
from app.models.car import Car
from app.models.address import Address
from app.schemas.trip import TripCreate, TripResponse, TripUpdate

router = APIRouter(prefix="/trips", tags=["trips"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
def create_trip(trip: TripCreate, db: Session = Depends(get_db)):
    """Создание новой поездки"""
    try:
        # Проверяем существование водителя
        driver = db.query(User).filter(User.user_id == trip.driver_id).first()
        if not driver or not driver.is_driver:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Driver not found or user is not a driver"
            )
        
        # Проверяем существование машины и принадлежность водителю
        car = db.query(Car).filter(
            Car.car_id == trip.car_id,
            Car.user_id == trip.driver_id
        ).first()
        if not car:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Car not found or does not belong to driver"
            )
        
        # Проверяем существование адресов
        start_address = db.query(Address).filter(Address.address_id == trip.start_address_id).first()
        end_address = db.query(Address).filter(Address.address_id == trip.end_address_id).first()
        if not start_address or not end_address:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Start or end address not found"
            )
        
        # Проверяем, что departure_time в будущем
        if trip.departure_time <= datetime.now():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Departure time must be in the future"
            )
        
        # Проверяем вместимость машины
        if trip.total_seats > car.capacity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Car capacity is {car.capacity}, requested {trip.total_seats}"
            )
        
        db_trip = Trip(
            **trip.model_dump(),
            available_seats=trip.total_seats,
            trip_status="scheduled"
        )
        db.add(db_trip)
        db.commit()
        db.refresh(db_trip)
        
        logger.info(f"Trip created: {db_trip.trip_id}")
        return db_trip
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error"
        )


@router.get("/", response_model=List[TripResponse])
def read_trips(
    skip: int = 0,
    limit: int = 100,
    driver_id: Optional[int] = None,
    start_city: Optional[str] = None,
    end_city: Optional[str] = None,
    departure_from: Optional[datetime] = None,
    departure_to: Optional[datetime] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_seats: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получение списка поездок с расширенной фильтрацией"""
    # НАЧАЛО ОТЛАДКИ - удалите этот код после проверки
    total_count = db.query(Trip).count()
    logger.info(f"Total trips in database: {total_count}")
    # КОНЕЦ ОТЛАДКИ
    
    query = db.query(Trip)
    
    # НЕ фильтруем по умолчанию отмененные поездки
    # query = query.filter(Trip.trip_status != "cancelled")  # УДАЛИТЬ ЭТУ СТРОКУ!
    
    if driver_id is not None:
        query = query.filter(Trip.driver_id == driver_id)
    if start_city is not None:
        query = query.join(Address, Trip.start_address_id == Address.address_id)
        query = query.filter(Address.city.ilike(f"%{start_city}%"))
    if end_city is not None:
        # Используем alias для второго join с Address
        from sqlalchemy.orm import aliased
        end_addr = aliased(Address)
        query = query.join(end_addr, Trip.end_address_id == end_addr.address_id)
        query = query.filter(end_addr.city.ilike(f"%{end_city}%"))
    if departure_from is not None:
        query = query.filter(Trip.departure_time >= departure_from)
    if departure_to is not None:
        query = query.filter(Trip.departure_time <= departure_to)
    if min_price is not None:
        query = query.filter(Trip.price_per_seat >= min_price)
    if max_price is not None:
        query = query.filter(Trip.price_per_seat <= max_price)
    if min_seats is not None:
        query = query.filter(Trip.available_seats >= min_seats)
    if status is not None:
        query = query.filter(Trip.trip_status == status)
    else:
        # Показываем все, кроме отмененных (опционально)
        query = query.filter(Trip.trip_status != "cancelled")
    
    # Сортировка по дате отправления
    query = query.order_by(Trip.departure_time.asc())
    
    # Еще отладка
    result_count = query.count()
    logger.info(f"Trips after filtering: {result_count}")
    
    trips = query.offset(skip).limit(limit).all()
    
    # Проверим, что получаем
    logger.info(f"Returning {len(trips)} trips")
    if trips:
        logger.info(f"First trip: ID={trips[0].trip_id}, status={trips[0].trip_status}")
    
    return trips


@router.get("/{trip_id}", response_model=TripResponse)
def read_trip(trip_id: int, db: Session = Depends(get_db)):
    """Получение поездки по ID"""
    trip = db.query(Trip).filter(Trip.trip_id == trip_id).first()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found"
        )
    return trip


@router.put("/{trip_id}", response_model=TripResponse)
def update_trip(trip_id: int, trip_update: TripUpdate, db: Session = Depends(get_db)):
    """Обновление поездки"""
    trip = db.query(Trip).filter(Trip.trip_id == trip_id).first()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found"
        )
    
    # Нельзя обновлять завершенные или отмененные поездки
    if trip.trip_status in ["completed", "cancelled"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update completed or cancelled trip"
        )
    
    update_data = trip_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(trip, field, value)
    
    db.commit()
    db.refresh(trip)
    logger.info(f"Trip updated: {trip_id}")
    return trip


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(trip_id: int, db: Session = Depends(get_db)):
    """Удаление поездки (фактически отмена)"""
    trip = db.query(Trip).filter(Trip.trip_id == trip_id).first()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found"
        )
    
    # Помечаем как отмененную вместо удаления
    trip.trip_status = "cancelled"
    db.commit()
    logger.info(f"Trip cancelled: {trip_id}")


@router.get("/search/active", response_model=List[TripResponse])
def search_active_trips(
    start_city: str = Query(..., description="City of departure"),
    end_city: str = Query(..., description="City of arrival"),
    departure_date: Optional[datetime] = None,
    min_seats: int = Query(1, ge=1),
    max_price: Optional[float] = None,
    db: Session = Depends(get_db)
):
    """Поиск активных поездок по маршруту"""
    query = db.query(Trip).filter(
        Trip.trip_status == "scheduled",
        Trip.available_seats >= min_seats,
        Trip.departure_time > datetime.now()
    )
    
    # Фильтр по городам
    query = query.join(Address, Trip.start_address_id == Address.address_id)
    query = query.filter(Address.city.ilike(f"%{start_city}%"))
    
    query = query.join(Address, Trip.end_address_id == Address.address_id)
    query = query.filter(Address.city.ilike(f"%{end_city}%"))
    
    if departure_date:
        start_of_day = departure_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)
        query = query.filter(Trip.departure_time.between(start_of_day, end_of_day))
    
    if max_price:
        query = query.filter(Trip.price_per_seat <= max_price)
    
    trips = query.order_by(Trip.departure_time.asc(), Trip.price_per_seat.asc()).limit(50).all()
    return trips


@router.put("/{trip_id}/status", response_model=TripResponse)
def update_trip_status(
    trip_id: int,
    new_status: str = Query(..., pattern="^(scheduled|active|completed|cancelled)$"),
    db: Session = Depends(get_db)
):
    """Обновление статуса поездки"""
    trip = db.query(Trip).filter(Trip.trip_id == trip_id).first()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found"
        )
    
    # Валидация перехода статусов
    valid_transitions = {
        "scheduled": ["active", "cancelled"],
        "active": ["completed", "cancelled"],
        "completed": [],
        "cancelled": []
    }
    
    if new_status not in valid_transitions[trip.trip_status]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot change status from {trip.trip_status} to {new_status}"
        )
    
    trip.trip_status = new_status
    db.commit()
    db.refresh(trip)
    
    logger.info(f"Trip {trip_id} status changed to {new_status}")
    return trip



from sqlalchemy import func


@router.get("/debug/test")
def test_trips(db: Session = Depends(get_db)):
    """Тестовый endpoint для проверки данных"""
    # Проверяем общее количество поездок
    total_trips = db.query(Trip).count()
    
    # Проверяем поездки по статусам
    status_counts = db.query(Trip.trip_status, func.count(Trip.trip_id))\
                     .group_by(Trip.trip_status).all()
    
    # Проверяем первые 5 поездок
    sample_trips = db.query(Trip).limit(5).all()
    
    return {
        "total_trips": total_trips,
        "status_counts": dict(status_counts),
        "sample_trips": [
            {
                "trip_id": t.trip_id,
                "driver_id": t.driver_id,
                "start_address_id": t.start_address_id,
                "end_address_id": t.end_address_id,
                "departure_time": t.departure_time.isoformat() if t.departure_time else None,
                "trip_status": t.trip_status,
                "available_seats": t.available_seats,
                "total_seats": t.total_seats
            }
            for t in sample_trips
        ]
    }