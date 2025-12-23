from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
import logging

from app.database import get_db
from app.models.payment import Payment
from app.models.booking import Booking
from app.models.user import User
from app.schemas.payment import PaymentCreate, PaymentResponse, PaymentUpdate

router = APIRouter(prefix="/payments", tags=["payments"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(payment: PaymentCreate, db: Session = Depends(get_db)):
    """Создание нового платежа"""
    try:
        # Проверяем существование бронирования
        booking = db.query(Booking).filter(Booking.booking_id == payment.booking_id).first()
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )
        
        # Проверяем существование плательщика и получателя
        payer = db.query(User).filter(User.user_id == payment.payer_id).first()
        recipient = db.query(User).filter(User.user_id == payment.recipient_id).first()
        if not payer or not recipient:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payer or recipient not found"
            )
        
        db_payment = Payment(**payment.model_dump())
        db.add(db_payment)
        db.commit()
        db.refresh(db_payment)
        
        logger.info(f"Payment created: {db_payment.payment_id}")
        return db_payment
        
    except IntegrityError as e:
        db.rollback()
        if "transaction_id" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Transaction ID already exists"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error"
        )


@router.get("/", response_model=List[PaymentResponse])
def read_payments(
    skip: int = 0,
    limit: int = 100,
    booking_id: int = None,
    payer_id: int = None,
    recipient_id: int = None,
    status: str = None,
    db: Session = Depends(get_db)
):
    """Получение списка платежей с фильтрацией"""
    query = db.query(Payment)
    
    if booking_id is not None:
        query = query.filter(Payment.booking_id == booking_id)
    if payer_id is not None:
        query = query.filter(Payment.payer_id == payer_id)
    if recipient_id is not None:
        query = query.filter(Payment.recipient_id == recipient_id)
    if status is not None:
        query = query.filter(Payment.payment_status == status)
    
    # Сортировка по дате создания (новые сначала)
    query = query.order_by(Payment.created_at.desc())
    
    payments = query.offset(skip).limit(limit).all()
    return payments


@router.get("/{payment_id}", response_model=PaymentResponse)
def read_payment(payment_id: int, db: Session = Depends(get_db)):
    """Получение платежа по ID"""
    payment = db.query(Payment).filter(Payment.payment_id == payment_id).first()
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    return payment


@router.put("/{payment_id}", response_model=PaymentResponse)
def update_payment(payment_id: int, payment_update: PaymentUpdate, db: Session = Depends(get_db)):
    """Обновление платежа"""
    payment = db.query(Payment).filter(Payment.payment_id == payment_id).first()
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    update_data = payment_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(payment, field, value)
    
    db.commit()
    db.refresh(payment)
    logger.info(f"Payment updated: {payment_id}")
    return payment


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    """Удаление платежа"""
    payment = db.query(Payment).filter(Payment.payment_id == payment_id).first()
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    db.delete(payment)
    db.commit()
    logger.info(f"Payment deleted: {payment_id}")