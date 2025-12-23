from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional
from decimal import Decimal


class UserProfileBase(BaseModel):
    first_name: str
    last_name: str
    date_of_birth: Optional[date] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None


class UserProfileResponse(UserProfileBase):
    model_config = ConfigDict(from_attributes=True)
    
    profile_id: int
    user_id: int
    rating: Decimal
    total_trips: int
    created_at: datetime
    updated_at: datetime