from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List, Optional
from datetime import datetime
import logging

from app.database import get_db
from app.models.booking import Booking
from app.models.trip import Trip
from app.models.user import User
from app.schemas.booking import BookingCreate, BookingResponse, BookingUpdate

router = APIRouter(prefix="/bookings", tags=["bookings"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(booking: BookingCreate, db: Session = Depends(get_db)):
    """Создание нового бронирования"""
    try:
        # Проверяем существование поездки
        trip = db.query(Trip).filter(Trip.trip_id == booking.trip_id).first()
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trip not found"
            )
        
        # Проверяем, что поездка еще не началась
        if trip.departure_time <= datetime.now():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot book a trip that has already departed"
            )
        
        # Проверяем, что поездка не отменена
        if trip.trip_status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot book a cancelled trip"
            )
        
        # Проверяем существование пассажира
        passenger = db.query(User).filter(User.user_id == booking.passenger_id).first()
        if not passenger:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Passenger not found"
            )
        
        # Проверяем, что пассажир не является водителем этой поездки
        if passenger.user_id == trip.driver_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Driver cannot book their own trip"
            )
        
        # Проверяем, что пассажир еще не забронировал эту поездку
        existing_booking = db.query(Booking).filter(
            Booking.trip_id == booking.trip_id,
            Booking.passenger_id == booking.passenger_id
        ).first()
        
        if existing_booking:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passenger already booked this trip"
            )
        
        # Рассчитываем общую цену
        total_price = trip.price_per_seat * booking.seats_booked
        
        db_booking = Booking(
            **booking.model_dump(),
            total_price=total_price,
            booking_status="confirmed",
            booked_at=datetime.now()
        )
        db.add(db_booking)
        db.commit()
        db.refresh(db_booking)
        
        logger.info(f"Booking created: {db_booking.booking_id} for trip {booking.trip_id}")
        return db_booking
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error"
        )


@router.get("/", response_model=List[BookingResponse])
def read_bookings(
    skip: int = 0,
    limit: int = 100,
    passenger_id: Optional[int] = None,
    trip_id: Optional[int] = None,
    status: Optional[str] = None,
    booked_from: Optional[datetime] = None,
    booked_to: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """Получение списка бронирований с фильтрацией"""
    query = db.query(Booking)
    
    if passenger_id is not None:
        query = query.filter(Booking.passenger_id == passenger_id)
    if trip_id is not None:
        query = query.filter(Booking.trip_id == trip_id)
    if status is not None:
        query = query.filter(Booking.booking_status == status)
    if booked_from is not None:
        query = query.filter(Booking.booked_at >= booked_from)
    if booked_to is not None:
        query = query.filter(Booking.booked_at <= booked_to)
    
    # Сортировка по дате бронирования (новые сначала)
    query = query.order_by(Booking.booked_at.desc())
    
    bookings = query.offset(skip).limit(limit).all()
    return bookings


@router.get("/{booking_id}", response_model=BookingResponse)
def read_booking(booking_id: int, db: Session = Depends(get_db)):
    """Получение бронирования по ID"""
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found"
        )
    return booking


@router.put("/{booking_id}", response_model=BookingResponse)
def update_booking(booking_id: int, booking_update: BookingUpdate, db: Session = Depends(get_db)):
    """Обновление бронирования"""
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found"
        )
    
    # Нельзя обновлять отмененные или завершенные бронирования
    if booking.booking_status in ["cancelled", "completed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update cancelled or completed booking"
        )
    
    update_data = booking_update.model_dump(exclude_unset=True)
    
    # Если меняем количество мест, нужно пересчитать цену
    if "seats_booked" in update_data:
        trip = db.query(Trip).filter(Trip.trip_id == booking.trip_id).first()
        update_data["total_price"] = trip.price_per_seat * update_data["seats_booked"]
    
    # Если отменяем бронирование
    if "booking_status" in update_data and update_data["booking_status"] == "cancelled":
        update_data["cancelled_at"] = datetime.now()
    
    for field, value in update_data.items():
        setattr(booking, field, value)
    
    db.commit()
    db.refresh(booking)
    logger.info(f"Booking updated: {booking_id}")
    return booking


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(booking_id: int, db: Session = Depends(get_db)):
    """Удаление бронирования (отмена)"""
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found"
        )
    
    # Проверяем, можно ли отменить (до отправления больше 2 часов)
    trip = db.query(Trip).filter(Trip.trip_id == booking.trip_id).first()
    time_until_departure = trip.departure_time - datetime.now()
    
    if time_until_departure.total_seconds() <= 7200:  # 2 часа в секундах
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel booking less than 2 hours before departure"
        )
    
    booking.booking_status = "cancelled"
    booking.cancelled_at = datetime.now()
    db.commit()
    logger.info(f"Booking cancelled: {booking_id}")


@router.get("/trip/{trip_id}", response_model=List[BookingResponse])
def get_trip_bookings(trip_id: int, db: Session = Depends(get_db)):
    """Получение всех бронирований для поездки"""
    trip = db.query(Trip).filter(Trip.trip_id == trip_id).first()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found"
        )
    
    bookings = db.query(Booking).filter(
        Booking.trip_id == trip_id,
        Booking.booking_status.in_(["confirmed", "completed"])
    ).all()
    
    return bookings


@router.get("/user/{user_id}/stats")
def get_user_booking_stats(user_id: int, db: Session = Depends(get_db)):
    """Получение статистики бронирований пользователя"""
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    stats = db.query(
        Booking.booking_status,
        func.count(Booking.booking_id).label("count"),
        func.sum(Booking.total_price).label("total_spent"),
        func.sum(Booking.seats_booked).label("total_seats")
    ).filter(
        Booking.passenger_id == user_id
    ).group_by(
        Booking.booking_status
    ).all()
    
    return {
        "user_id": user_id,
        "stats": [
            {
                "status": status,
                "count": count,
                "total_spent": float(total_spent or 0),
                "total_seats": total_seats or 0
            }
            for status, count, total_spent, total_seats in stats
        ]
    }