from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, List


class PopularRoutesReport(BaseModel):
    route_id: int
    start_city: str
    end_city: str
    total_trips: int
    total_passengers: int
    avg_price: float
    popularity_rank: int


class DriverEarningsReport(BaseModel):
    driver_id: int
    total_trips: int
    completed_trips: int
    cancelled_trips: int
    total_passengers: int
    total_earnings: float
    avg_rating: float
    avg_occupancy: float


class UserStatisticsReport(BaseModel):
    user_id: int
    username: str
    email: str
    is_driver: bool
    first_name: str
    last_name: str
    rating: float
    total_trips: int
    total_driver_trips: int
    driver_earnings: float
    driver_avg_rating: float
    total_passenger_trips: int
    total_spent: float
    passenger_avg_rating: float


class MonthlyEarningsReport(BaseModel):
    month_number: int
    month_name: str
    total_trips: int
    total_bookings: int
    total_earnings: float
    avg_booking_value: float


class TripAnalyticsReport(BaseModel):
    trip_id: int
    driver_id: int
    driver_username: str
    route: str
    start_city: str
    end_city: str
    departure_time: datetime
    estimated_arrival_time: datetime
    price_per_seat: float
    total_seats: int
    available_seats: int
    booked_seats: int
    occupancy_rate: float
    trip_status: str
    total_bookings: int
    total_passengers: int
    total_earnings: float
    avg_rating: float
    review_count: int