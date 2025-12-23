from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional
from decimal import Decimal


class PaymentBase(BaseModel):
    booking_id: int
    amount: Decimal = Field(..., ge=0)
    payment_method: str = Field(..., pattern="^(card|cash|bank_transfer|digital_wallet)$")
    transaction_id: Optional[str] = Field(None, max_length=100)


class PaymentCreate(PaymentBase):
    booking_id: int           # Добавьте, если нет
    payer_id: int      # Добавьте, если нет
    recipient_id: int


class PaymentUpdate(BaseModel):
    payment_status: Optional[str] = Field(None, pattern="^(pending|processing|completed|failed|refunded)$")
    transaction_id: Optional[str] = Field(None, max_length=100)
    paid_at: Optional[datetime] = None


class PaymentResponse(PaymentBase):
    model_config = ConfigDict(from_attributes=True)
    
    payment_id: int
    payer_id: int
    recipient_id: int
    payment_status: str
    paid_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime