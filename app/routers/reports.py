from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from typing import List, Optional
from datetime import datetime, timedelta
import logging

from app.database import get_db
from app.models import User, Trip, Booking, Payment, Review
from app.schemas.report import (
    PopularRoutesReport,
    DriverEarningsReport,
    UserStatisticsReport,
    MonthlyEarningsReport,
    TripAnalyticsReport
)

router = APIRouter(prefix="/reports", tags=["reports"])
logger = logging.getLogger(__name__)


@router.get("/popular-routes", response_model=List[PopularRoutesReport])
def get_popular_routes(
    limit: int = Query(10, ge=1, le=50),
    days_back: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Получение отчета по популярным маршрутам (чистый SQL)"""
    try:
        # Используем чистый SQL для сложного запроса с JOIN и агрегатами
        sql = text("""
            SELECT 
                ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT t.trip_id) DESC, 
                                  COUNT(b.booking_id) DESC) as route_id,
                a1.city as start_city,
                a2.city as end_city,
                COUNT(DISTINCT t.trip_id) as total_trips,
                COUNT(b.booking_id) as total_passengers,
                AVG(t.price_per_seat) as avg_price,
                RANK() OVER (ORDER BY COUNT(DISTINCT t.trip_id) DESC) as popularity_rank
            FROM trips t
            JOIN addresses a1 ON t.start_address_id = a1.address_id
            JOIN addresses a2 ON t.end_address_id = a2.address_id
            LEFT JOIN bookings b ON t.trip_id = b.trip_id 
                AND b.booking_status IN ('confirmed', 'completed')
            WHERE t.departure_time >= CURRENT_DATE - INTERVAL ':days_back days'
                AND t.trip_status = 'completed'
            GROUP BY a1.city, a2.city
            ORDER BY total_trips DESC, total_passengers DESC
            LIMIT :limit
        """)
        
        result = db.execute(sql, {"limit": limit, "days_back": days_back})
        routes = []
        
        for row in result:
            routes.append(PopularRoutesReport(
                route_id=row.route_id,
                start_city=row.start_city,
                end_city=row.end_city,
                total_trips=row.total_trips,
                total_passengers=row.total_passengers,
                avg_price=float(row.avg_price or 0),
                popularity_rank=row.popularity_rank
            ))
        
        return routes
        
    except Exception as e:
        logger.error(f"Error getting popular routes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating report"
        )


@router.get("/driver-earnings/{driver_id}", response_model=DriverEarningsReport)
def get_driver_earnings_report(
    driver_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """Отчет по доходам водителя (чистый SQL)"""
    try:
        # Проверяем существование водителя
        driver = db.query(User).filter(
            User.user_id == driver_id,
            User.is_driver == True
        ).first()
        
        if not driver:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Driver not found"
            )
        
        # Используем SQL функцию
        sql = text("""
            SELECT * FROM get_driver_statistics(
                :driver_id, 
                :start_date, 
                :end_date
            )
        """)
        
        result = db.execute(sql, {
            "driver_id": driver_id,
            "start_date": start_date,
            "end_date": end_date
        }).first()
        
        if not result:
            return DriverEarningsReport(
                driver_id=driver_id,
                total_trips=0,
                completed_trips=0,
                cancelled_trips=0,
                total_passengers=0,
                total_earnings=0,
                avg_rating=0,
                avg_occupancy=0
            )
        
        return DriverEarningsReport(
            driver_id=driver_id,
            total_trips=result.total_trips or 0,
            completed_trips=result.completed_trips or 0,
            cancelled_trips=result.cancelled_trips or 0,
            total_passengers=result.total_passengers or 0,
            total_earnings=float(result.total_earnings or 0),
            avg_rating=float(result.avg_rating or 0),
            avg_occupancy=float(result.avg_occupancy or 0)
        )
        
    except Exception as e:
        logger.error(f"Error getting driver earnings: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating report"
        )


@router.get("/user-statistics/{user_id}", response_model=UserStatisticsReport)
def get_user_statistics_report(user_id: int, db: Session = Depends(get_db)):
    """Статистика по пользователю (через представление)"""
    try:
        sql = text("""
            SELECT * FROM user_statistics WHERE user_id = :user_id
        """)
        
        result = db.execute(sql, {"user_id": user_id}).first()
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User statistics not found"
            )
        
        return UserStatisticsReport(
            user_id=result.user_id,
            username=result.username,
            email=result.email,
            is_driver=result.is_driver,
            first_name=result.first_name,
            last_name=result.last_name,
            rating=float(result.rating or 0),
            total_trips=result.total_trips or 0,
            total_driver_trips=result.total_driver_trips or 0,
            driver_earnings=float(result.driver_earnings or 0),
            driver_avg_rating=float(result.driver_avg_rating or 0),
            total_passenger_trips=result.total_passenger_trips or 0,
            total_spent=float(result.total_spent or 0),
            passenger_avg_rating=float(result.passenger_avg_rating or 0)
        )
        
    except Exception as e:
        logger.error(f"Error getting user statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating report"
        )


@router.get("/monthly-earnings", response_model=List[MonthlyEarningsReport])
def get_monthly_earnings_report(
    year: int = Query(None, ge=2020, le=2030),
    db: Session = Depends(get_db)
):
    """Ежемесячный отчет по доходам"""
    try:
        if not year:
            year = datetime.now().year
        
        sql = text("""
            SELECT * FROM get_monthly_earnings_report(:year)
        """)
        
        result = db.execute(sql, {"year": year})
        report = []
        
        for row in result:
            report.append(MonthlyEarningsReport(
                month_number=row.month_number,
                month_name=row.month_name.strip(),
                total_trips=row.total_trips or 0,
                total_bookings=row.total_bookings or 0,
                total_earnings=float(row.total_earnings or 0),
                avg_booking_value=float(row.avg_booking_value or 0)
            ))
        
        return report
        
    except Exception as e:
        logger.error(f"Error getting monthly earnings: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating report"
        )


@router.get("/trip-analytics/{trip_id}", response_model=TripAnalyticsReport)
def get_trip_analytics(trip_id: int, db: Session = Depends(get_db)):
    """Аналитика по конкретной поездке"""
    try:
        sql = text("""
            SELECT * FROM trip_analytics WHERE trip_id = :trip_id
        """)
        
        result = db.execute(sql, {"trip_id": trip_id}).first()
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trip analytics not found"
            )
        
        return TripAnalyticsReport(
            trip_id=result.trip_id,
            driver_id=result.driver_id,
            driver_username=result.driver_username,
            route=result.route,
            start_city=result.start_city,
            end_city=result.end_city,
            departure_time=result.departure_time,
            estimated_arrival_time=result.estimated_arrival_time,
            price_per_seat=float(result.price_per_seat),
            total_seats=result.total_seats,
            available_seats=result.available_seats,
            booked_seats=result.booked_seats,
            occupancy_rate=float(result.occupancy_rate or 0),
            trip_status=result.trip_status,
            total_bookings=result.total_bookings or 0,
            total_passengers=result.total_passengers or 0,
            total_earnings=float(result.total_earnings or 0),
            avg_rating=float(result.avg_rating or 0),
            review_count=result.review_count or 0
        )
        
    except Exception as e:
        logger.error(f"Error getting trip analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating report"
        )


@router.get("/daily-bookings")
def get_daily_bookings_report(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db)
):
    """Ежедневный отчет по бронированиям"""
    try:
        sql = text("""
            SELECT * FROM daily_booking_report 
            WHERE booking_date >= CURRENT_DATE - INTERVAL ':days days'
            ORDER BY booking_date DESC
        """)
        
        result = db.execute(sql, {"days": days})
        report = []
        
        for row in result:
            report.append({
                "booking_date": row.booking_date,
                "total_bookings": row.total_bookings or 0,
                "unique_passengers": row.unique_passengers or 0,
                "unique_drivers": row.unique_drivers or 0,
                "total_seats_booked": row.total_seats_booked or 0,
                "total_revenue": float(row.total_revenue or 0),
                "avg_booking_value": float(row.avg_booking_value or 0),
                "cancelled_bookings": row.cancelled_bookings or 0,
                "cancellation_rate": float(row.cancellation_rate or 0)
            })
        
        return report
        
    except Exception as e:
        logger.error(f"Error getting daily bookings: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating report"
        )


@router.get("/driver-leaderboard", response_model=List[dict])
def get_driver_leaderboard(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Рейтинг водителей"""
    try:
        sql = text("""
            SELECT * FROM driver_leaderboard 
            ORDER BY rank_position 
            LIMIT :limit
        """)
        
        result = db.execute(sql, {"limit": limit})
        leaderboard = []
        
        for row in result:
            leaderboard.append({
                "user_id": row.user_id,
                "username": row.username,
                "first_name": row.first_name,
                "last_name": row.last_name,
                "current_rating": float(row.current_rating or 0),
                "completed_trips": row.completed_trips or 0,
                "total_earnings": float(row.total_earnings or 0),
                "avg_occupancy_rate": float(row.avg_occupancy_rate or 0),
                "total_reviews": row.total_reviews or 0,
                "rank_position": row.rank_position
            })
        
        return leaderboard
        
    except Exception as e:
        logger.error(f"Error getting driver leaderboard: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating report"
        )