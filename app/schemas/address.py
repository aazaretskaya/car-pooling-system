from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional
from decimal import Decimal


class AddressBase(BaseModel):
    address_type: Optional[str] = Field(None, pattern="^(home|work|frequent|other)$")
    country: str = Field(..., min_length=2, max_length=100)
    city: str = Field(..., min_length=2, max_length=100)
    street: str = Field(..., min_length=2, max_length=200)
    building: Optional[str] = Field(None, max_length=20)
    apartment: Optional[str] = Field(None, max_length=20)
    postal_code: Optional[str] = Field(None, max_length=20)
    latitude: Optional[Decimal] = Field(None, ge=-90, le=90)
    longitude: Optional[Decimal] = Field(None, ge=-180, le=180)
    is_default: bool = False


class AddressCreate(AddressBase):
    user_id: int


class AddressUpdate(BaseModel):
    address_type: Optional[str] = Field(None, pattern="^(home|work|frequent|other)$")
    country: Optional[str] = Field(None, min_length=2, max_length=100)
    city: Optional[str] = Field(None, min_length=2, max_length=100)
    street: Optional[str] = Field(None, min_length=2, max_length=200)
    building: Optional[str] = Field(None, max_length=20)
    apartment: Optional[str] = Field(None, max_length=20)
    postal_code: Optional[str] = Field(None, max_length=20)
    latitude: Optional[Decimal] = Field(None, ge=-90, le=90)
    longitude: Optional[Decimal] = Field(None, ge=-180, le=180)
    is_default: Optional[bool] = None


class AddressResponse(AddressBase):
    model_config = ConfigDict(from_attributes=True)
    
    address_id: int
    user_id: int
    created_at: datetime