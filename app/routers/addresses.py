from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import logging

from app.database import get_db
from app.models.address import Address
from app.models.user import User
from app.schemas.address import AddressCreate, AddressResponse, AddressUpdate

router = APIRouter(prefix="/addresses", tags=["addresses"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
def create_address(address: AddressCreate, db: Session = Depends(get_db)):
    """Создание нового адреса"""
    # Проверяем существование пользователя
    user = db.query(User).filter(User.user_id == address.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Если устанавливается адрес по умолчанию, сбрасываем другие
    if address.is_default:
        db.query(Address).filter(
            Address.user_id == address.user_id,
            Address.is_default == True
        ).update({"is_default": False})
    
    db_address = Address(**address.model_dump())
    db.add(db_address)
    db.commit()
    db.refresh(db_address)
    
    logger.info(f"Address created for user: {address.user_id}")
    return db_address


@router.get("/", response_model=List[AddressResponse])
def read_addresses(
    skip: int = 0,
    limit: int = 100,
    user_id: int = None,
    city: str = None,
    country: str = None,
    db: Session = Depends(get_db)
):
    """Получение списка адресов с фильтрацией"""
    query = db.query(Address)
    
    if user_id is not None:
        query = query.filter(Address.user_id == user_id)
    if city is not None:
        query = query.filter(Address.city.ilike(f"%{city}%"))
    if country is not None:
        query = query.filter(Address.country.ilike(f"%{country}%"))
    
    addresses = query.offset(skip).limit(limit).all()
    return addresses


@router.get("/{address_id}", response_model=AddressResponse)
def read_address(address_id: int, db: Session = Depends(get_db)):
    """Получение адреса по ID"""
    address = db.query(Address).filter(Address.address_id == address_id).first()
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found"
        )
    return address


@router.put("/{address_id}", response_model=AddressResponse)
def update_address(address_id: int, address_update: AddressUpdate, db: Session = Depends(get_db)):
    """Обновление адреса"""
    address = db.query(Address).filter(Address.address_id == address_id).first()
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found"
        )
    
    update_data = address_update.model_dump(exclude_unset=True)
    
    # Если устанавливается адрес по умолчанию, сбрасываем другие
    if update_data.get('is_default'):
        db.query(Address).filter(
            Address.user_id == address.user_id,
            Address.is_default == True,
            Address.address_id != address_id
        ).update({"is_default": False})
    
    for field, value in update_data.items():
        setattr(address, field, value)
    
    db.commit()
    db.refresh(address)
    logger.info(f"Address updated: {address_id}")
    return address


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(address_id: int, db: Session = Depends(get_db)):
    """Удаление адреса"""
    address = db.query(Address).filter(Address.address_id == address_id).first()
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found"
        )
    
    db.delete(address)
    db.commit()
    logger.info(f"Address deleted: {address_id}")


@router.get("/user/{user_id}/default", response_model=AddressResponse)
def get_user_default_address(user_id: int, db: Session = Depends(get_db)):
    """Получение адреса по умолчанию пользователя"""
    address = db.query(Address).filter(
        Address.user_id == user_id,
        Address.is_default == True
    ).first()
    
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Default address not found"
        )
    
    return address