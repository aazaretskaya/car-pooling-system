from pydantic import BaseModel, ConfigDict, Field, validator
from datetime import datetime
from typing import Optional
from decimal import Decimal


class BookingBase(BaseModel):
    trip_id: int
    seats_booked: int = Field(..., ge=1, le=8)
    special_requests: Optional[str] = None
    
    @validator('seats_booked')
    def validate_seats(cls, v):
        if v < 1 or v > 8:
            raise ValueError('seats_booked must be between 1 and 8')
        return v


class BookingCreate(BookingBase):
    trip_id: int           # Добавьте, если нет
    passenger_id: int      # Добавьте, если нет


class BookingUpdate(BaseModel):
    seats_booked: Optional[int] = Field(None, ge=1, le=8)
    special_requests: Optional[str] = None
    booking_status: Optional[str] = Field(None, pattern="^(pending|confirmed|cancelled|completed)$")


class BookingResponse(BookingBase):
    model_config = ConfigDict(from_attributes=True)
    
    booking_id: int
    passenger_id: int
    total_price: Decimal
    booking_status: str
    booked_at: datetime
    cancelled_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime