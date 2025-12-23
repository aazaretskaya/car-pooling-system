from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional
from decimal import Decimal


class CarBase(BaseModel):
    make: str = Field(..., min_length=1, max_length=50)
    model: str = Field(..., min_length=1, max_length=50)
    year: int = Field(..., ge=2000, le=2025)
    license_plate: str = Field(..., min_length=5, max_length=20)
    color: Optional[str] = Field(None, max_length=30)
    capacity: int = Field(..., ge=2, le=8)
    comfort_level: Optional[str] = Field(None, pattern="^(economy|comfort|business|luxury)$")
    is_active: bool = True


class CarCreate(CarBase):
    user_id: int


class CarUpdate(BaseModel):
    color: Optional[str] = Field(None, max_length=30)
    capacity: Optional[int] = Field(None, ge=2, le=8)
    comfort_level: Optional[str] = Field(None, pattern="^(economy|comfort|business|luxury)$")
    is_active: Optional[bool] = None


class CarResponse(CarBase):
    model_config = ConfigDict(from_attributes=True)
    
    car_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime