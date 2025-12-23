from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
import logging

from app.database import get_db
from app.models.car import Car
from app.models.user import User
from app.schemas.car import CarCreate, CarResponse, CarUpdate

router = APIRouter(prefix="/cars", tags=["cars"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=CarResponse, status_code=status.HTTP_201_CREATED)
def create_car(car: CarCreate, db: Session = Depends(get_db)):
    """Создание новой машины"""
    try:
        # Проверяем существование пользователя
        user = db.query(User).filter(User.user_id == car.user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if not user.is_driver:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is not a driver"
            )
        
        db_car = Car(**car.model_dump())
        db.add(db_car)
        db.commit()
        db.refresh(db_car)
        
        logger.info(f"Car created: {car.license_plate}")
        return db_car
        
    except IntegrityError as e:
        db.rollback()
        if "license_plate" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="License plate already exists"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error"
        )


@router.get("/", response_model=List[CarResponse])
def read_cars(
    skip: int = 0, 
    limit: int = 100,
    user_id: int = None,
    is_active: bool = None,
    db: Session = Depends(get_db)
):
    """Получение списка машин с фильтрацией"""
    query = db.query(Car)
    
    if user_id is not None:
        query = query.filter(Car.user_id == user_id)
    if is_active is not None:
        query = query.filter(Car.is_active == is_active)
    
    cars = query.offset(skip).limit(limit).all()
    return cars


@router.get("/{car_id}", response_model=CarResponse)
def read_car(car_id: int, db: Session = Depends(get_db)):
    """Получение машины по ID"""
    car = db.query(Car).filter(Car.car_id == car_id).first()
    if not car:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Car not found"
        )
    return car


@router.put("/{car_id}", response_model=CarResponse)
def update_car(car_id: int, car_update: CarUpdate, db: Session = Depends(get_db)):
    """Обновление машины"""
    car = db.query(Car).filter(Car.car_id == car_id).first()
    if not car:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Car not found"
        )
    
    update_data = car_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(car, field, value)
    
    db.commit()
    db.refresh(car)
    logger.info(f"Car updated: {car_id}")
    return car


@router.delete("/{car_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_car(car_id: int, db: Session = Depends(get_db)):
    """Удаление машины"""
    car = db.query(Car).filter(Car.car_id == car_id).first()
    if not car:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Car not found"
        )
    
    db.delete(car)
    db.commit()
    logger.info(f"Car deleted: {car_id}")


@router.get("/user/{user_id}", response_model=List[CarResponse])
def get_user_cars(user_id: int, db: Session = Depends(get_db)):
    """Получение всех машин пользователя"""
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    cars = db.query(Car).filter(Car.user_id == user_id).all()
    return cars