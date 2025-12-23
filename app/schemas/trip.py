from pydantic import BaseModel, ConfigDict, Field, validator
from datetime import datetime
from typing import Optional
from decimal import Decimal


class TripBase(BaseModel):
    car_id: int
    start_address_id: int
    end_address_id: int
    departure_time: datetime
    estimated_arrival_time: datetime
    price_per_seat: Decimal = Field(..., ge=0)
    total_seats: int = Field(..., ge=1, le=8)
    description: Optional[str] = None
    rules: Optional[str] = None
    
    @validator('estimated_arrival_time')
    def validate_arrival_time(cls, v, values):
        if 'departure_time' in values and v <= values['departure_time']:
            raise ValueError('estimated_arrival_time must be after departure_time')
        return v
    
    @validator('end_address_id')
    def validate_different_addresses(cls, v, values):
        if 'start_address_id' in values and v == values['start_address_id']:
            raise ValueError('start and end addresses must be different')
        return v


class TripCreate(TripBase):
    driver_id: int


class TripUpdate(BaseModel):
    departure_time: Optional[datetime] = None
    estimated_arrival_time: Optional[datetime] = None
    price_per_seat: Optional[Decimal] = Field(None, ge=0)
    description: Optional[str] = None
    rules: Optional[str] = None
    trip_status: Optional[str] = Field(None, pattern="^(scheduled|active|completed|cancelled)$")
    
    @validator('estimated_arrival_time')
    def validate_arrival_time(cls, v, values):
        if v is not None and 'departure_time' in values and values['departure_time'] is not None:
            if v <= values['departure_time']:
                raise ValueError('estimated_arrival_time must be after departure_time')
        return v


class TripResponse(TripBase):
    model_config = ConfigDict(from_attributes=True)
    
    trip_id: int
    driver_id: int
    available_seats: int
    trip_status: str
    created_at: datetime
    updated_at: datetime