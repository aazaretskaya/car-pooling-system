from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    username: str
    email: EmailStr
    phone: Optional[str] = None
    is_driver: bool = False


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    phone: Optional[str] = None
    is_driver: Optional[bool] = None
    is_active: Optional[bool] = None


class UserInDB(UserBase):
    model_config = ConfigDict(from_attributes=True)
    
    user_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserResponse(UserInDB):
    pass