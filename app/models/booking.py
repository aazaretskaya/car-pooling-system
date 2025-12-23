from sqlalchemy import Column, Integer, String, Text, DECIMAL, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy import and_, ForeignKey
from app.database import Base


class Booking(Base):
    __tablename__ = "bookings"
    
    booking_id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.trip_id", ondelete="CASCADE"), nullable=False)
    passenger_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    seats_booked = Column(Integer, nullable=False)
    total_price = Column(DECIMAL(10, 2), nullable=False)
    booking_status = Column(String(20), default="confirmed")
    special_requests = Column(Text)
    booked_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    cancelled_at = Column(TIMESTAMP)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    
    # Relationships
    trip = relationship("Trip", back_populates="bookings")
    passenger = relationship("User", foreign_keys=[passenger_id], back_populates="bookings")
    payment = relationship("Payment", back_populates="booking", uselist=False, cascade="all, delete-orphan")
    review = relationship(
    "Review",
    primaryjoin="""and_(
        foreign(Booking.trip_id) == remote(Review.trip_id),
        foreign(Booking.passenger_id) == remote(Review.reviewer_id)
    )""",
    uselist=False,
    viewonly=True
)