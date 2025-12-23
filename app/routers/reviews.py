from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
import logging

from app.database import get_db
from app.models.review import Review
from app.models.trip import Trip
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewResponse, ReviewUpdate

router = APIRouter(prefix="/reviews", tags=["reviews"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(review: ReviewCreate, db: Session = Depends(get_db)):
    """Создание нового отзыва"""
    try:
        # Проверяем существование поездки
        trip = db.query(Trip).filter(Trip.trip_id == review.trip_id).first()
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trip not found"
            )
        
        # Проверяем существование пользователей (reviewer и reviewed_user)
        reviewer = db.query(User).filter(User.user_id == review.reviewer_id).first()
        reviewed_user = db.query(User).filter(User.user_id == review.reviewed_user_id).first()
        if not reviewer or not reviewed_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reviewer or reviewed user not found"
            )
        
        # Проверяем, что reviewer и reviewed_user разные
        if reviewer.user_id == reviewed_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reviewer and reviewed user must be different"
            )
        
        # Проверяем, что отзыв на эту поездку от этого пользователя еще не оставлен
        existing_review = db.query(Review).filter(
            Review.trip_id == review.trip_id,
            Review.reviewer_id == review.reviewer_id,
            Review.reviewed_user_id == review.reviewed_user_id
        ).first()
        if existing_review:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Review already exists for this trip and users"
            )
        
        db_review = Review(**review.model_dump())
        db.add(db_review)
        db.commit()
        db.refresh(db_review)
        
        logger.info(f"Review created: {db_review.review_id}")
        return db_review
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error"
        )


@router.get("/", response_model=List[ReviewResponse])
def read_reviews(
    skip: int = 0,
    limit: int = 100,
    trip_id: int = None,
    reviewer_id: int = None,
    reviewed_user_id: int = None,
    rating: int = None,
    db: Session = Depends(get_db)
):
    """Получение списка отзывов с фильтрацией"""
    query = db.query(Review)
    
    if trip_id is not None:
        query = query.filter(Review.trip_id == trip_id)
    if reviewer_id is not None:
        query = query.filter(Review.reviewer_id == reviewer_id)
    if reviewed_user_id is not None:
        query = query.filter(Review.reviewed_user_id == reviewed_user_id)
    if rating is not None:
        query = query.filter(Review.rating == rating)
    
    # Сортировка по дате создания (новые сначала)
    query = query.order_by(Review.created_at.desc())
    
    reviews = query.offset(skip).limit(limit).all()
    return reviews


@router.get("/{review_id}", response_model=ReviewResponse)
def read_review(review_id: int, db: Session = Depends(get_db)):
    """Получение отзыва по ID"""
    review = db.query(Review).filter(Review.review_id == review_id).first()
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found"
        )
    return review


@router.put("/{review_id}", response_model=ReviewResponse)
def update_review(review_id: int, review_update: ReviewUpdate, db: Session = Depends(get_db)):
    """Обновление отзыва"""
    review = db.query(Review).filter(Review.review_id == review_id).first()
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found"
        )
    
    update_data = review_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(review, field, value)
    
    db.commit()
    db.refresh(review)
    logger.info(f"Review updated: {review_id}")
    return review


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: int, db: Session = Depends(get_db)):
    """Удаление отзыва"""
    review = db.query(Review).filter(Review.review_id == review_id).first()
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found"
        )
    
    db.delete(review)
    db.commit()
    logger.info(f"Review deleted: {review_id}")