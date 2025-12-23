from sqlalchemy import Column, Integer, String, Text, DECIMAL, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Trip(Base):
    __tablename__ = "trips"
    
    trip_id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    car_id = Column(Integer, ForeignKey("cars.car_id", ondelete="CASCADE"), nullable=False)
    start_address_id = Column(Integer, ForeignKey("addresses.address_id"), nullable=False)
    end_address_id = Column(Integer, ForeignKey("addresses.address_id"), nullable=False)
    departure_time = Column(TIMESTAMP, nullable=False)
    estimated_arrival_time = Column(TIMESTAMP, nullable=False)
    price_per_seat = Column(DECIMAL(10, 2), nullable=False)
    available_seats = Column(Integer, nullable=False)
    total_seats = Column(Integer, nullable=False)
    trip_status = Column(String(20), default="scheduled")
    description = Column(Text)
    rules = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    
    # Relationships
    driver = relationship("User", foreign_keys=[driver_id], back_populates="driven_trips")
    car = relationship("Car", back_populates="trips")
    start_address = relationship("Address", foreign_keys=[start_address_id], back_populates="start_trips")
    end_address = relationship("Address", foreign_keys=[end_address_id], back_populates="end_trips")
    bookings = relationship("Booking", back_populates="trip", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="trip", cascade="all, delete-orphan")