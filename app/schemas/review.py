from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional


class ReviewBase(BaseModel):
    trip_id: int
    reviewed_user_id: int
    role: str = Field(..., pattern="^(driver|passenger)$")
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None
    is_anonymous: bool = False


class ReviewCreate(ReviewBase):
    trip_id: int
    reviewed_user_id: int
    reviewer_id: int


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    comment: Optional[str] = None
    is_anonymous: Optional[bool] = None


class ReviewResponse(ReviewBase):
    model_config = ConfigDict(from_attributes=True)
    
    review_id: int
    reviewer_id: int
    created_at: datetime
    updated_at: datetime