from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
import logging

from app.database import get_db
from app.models.user import User
from app.models.user_profile import UserProfile
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.schemas.user_profile import UserProfileCreate, UserProfileResponse, UserProfileUpdate

router = APIRouter(prefix="/users", tags=["users"])
logger = logging.getLogger(__name__)


def validate_user_id(user_id: int):
    """Валидация ID пользователя - проверка на отрицательные значения"""
    if user_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User ID must be a positive integer"
        )


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Создание нового пользователя"""
    try:
        # В реальном приложении здесь должно быть хеширование пароля
        db_user = User(
            username=user.username,
            email=user.email,
            password_hash=user.password,  # Внимание: нужно хешировать!
            phone=user.phone,
            is_driver=user.is_driver
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        logger.info(f"User created: {user.username}")
        return db_user
        
    except IntegrityError as e:
        db.rollback()
        if "username" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists"
            )
        elif "email" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error"
        )


@router.get("/", response_model=List[UserResponse])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Получение списка пользователей"""
    users = db.query(User).offset(skip).limit(limit).all()
    return users


@router.get("/{user_id}", response_model=UserResponse)
def read_user(user_id: int, db: Session = Depends(get_db)):
    """Получение пользователя по ID"""
    # Валидация ID
    validate_user_id(user_id)
    
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user


@router.put("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_update: UserUpdate, db: Session = Depends(get_db)):
    """Обновление пользователя"""
    # Валидация ID
    validate_user_id(user_id)
    
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    update_data = user_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    db.commit()
    db.refresh(user)
    logger.info(f"User updated: {user_id}")
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """Удаление пользователя (каскадное через CASCADE constraint)"""
    # Валидация ID
    validate_user_id(user_id)
    
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    db.delete(user)
    db.commit()
    logger.info(f"User deleted: {user_id}")


@router.post("/{user_id}/profile", response_model=UserProfileResponse, status_code=status.HTTP_201_CREATED)
def create_user_profile(
    user_id: int, 
    profile: UserProfileCreate,
    db: Session = Depends(get_db)
):
    """Создание профиля пользователя"""
    # Валидация ID
    validate_user_id(user_id)
    
    # Проверяем существование пользователя
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Проверяем, не существует ли уже профиль
    existing_profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if existing_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile already exists for this user"
        )
    
    try:
        db_profile = UserProfile(
            user_id=user_id,
            first_name=profile.first_name,
            last_name=profile.last_name,
            date_of_birth=profile.date_of_birth,
            avatar_url=profile.avatar_url,
            bio=profile.bio
        )
        db.add(db_profile)
        db.commit()
        db.refresh(db_profile)
        
        logger.info(f"Profile created for user: {user_id}")
        return db_profile
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create profile"
        )


@router.get("/{user_id}/profile", response_model=UserProfileResponse)
def read_user_profile(user_id: int, db: Session = Depends(get_db)):
    """Получение профиля пользователя"""
    # Валидация ID
    validate_user_id(user_id)
    
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    return profile


@router.put("/{user_id}/profile", response_model=UserProfileResponse)
def update_user_profile(
    user_id: int, 
    profile_update: UserProfileUpdate, 
    db: Session = Depends(get_db)
):
    """Обновление профиля пользователя"""
    # Валидация ID
    validate_user_id(user_id)
    
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    update_data = profile_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)
    
    db.commit()
    db.refresh(profile)
    logger.info(f"Profile updated for user: {user_id}")
    return profile


@router.delete("/{user_id}/profile", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_profile(user_id: int, db: Session = Depends(get_db)):
    """Удаление профиля пользователя"""
    # Валидация ID
    validate_user_id(user_id)
    
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    db.delete(profile)
    db.commit()
    logger.info(f"Profile deleted for user: {user_id}")