-- Комплексная статистика пользователя с подзапросами и агрегацией
-- Замените :user_id на нужный ID пользователя
WITH user_stats AS (
    SELECT 
        u.user_id,
        u.username,
        u.email,
        u.is_driver,
        up.rating AS profile_rating,
        up.total_trips AS profile_total_trips
    FROM users u
    LEFT JOIN user_profiles up ON u.user_id = up.user_id
    WHERE u.user_id = :user_id  -- Параметр: ID пользователя
),
driver_stats AS (
    SELECT 
        t.driver_id,
        COUNT(DISTINCT t.trip_id) AS total_driven_trips,
        COUNT(DISTINCT b.booking_id) AS total_passengers_driven,
        COALESCE(SUM(p.amount), 0) AS total_earnings,
        ROUND(AVG(
            (t.total_seats - t.available_seats)::DECIMAL / 
            NULLIF(t.total_seats, 0) * 100
        ), 2) AS avg_occupancy_driver
    FROM trips t
    LEFT JOIN bookings b ON t.trip_id = b.trip_id 
        AND b.booking_status IN ('confirmed', 'completed')
    LEFT JOIN payments p ON b.booking_id = p.booking_id 
        AND p.payment_status = 'completed'
    WHERE t.driver_id = :user_id  -- Параметр: ID пользователя
        AND t.trip_status = 'completed'
    GROUP BY t.driver_id
),
passenger_stats AS (
    SELECT 
        b.passenger_id,
        COUNT(DISTINCT b.trip_id) AS total_booked_trips,
        SUM(b.seats_booked) AS total_seats_booked,
        COALESCE(SUM(p.amount), 0) AS total_spent,
        -- Подзапрос для расчета средней оценки как пассажира
        (
            SELECT ROUND(AVG(r2.rating), 2)
            FROM reviews r2
            WHERE r2.reviewed_user_id = b.passenger_id
                AND r2.role = 'passenger'
        ) AS avg_passenger_rating
    FROM bookings b
    LEFT JOIN payments p ON b.booking_id = p.booking_id 
        AND p.payment_status = 'completed'
    WHERE b.passenger_id = :user_id  -- Параметр: ID пользователя
        AND b.booking_status IN ('confirmed', 'completed')
    GROUP BY b.passenger_id
),
reviews_stats AS (
    SELECT 
        reviewer_id,
        COUNT(*) AS total_reviews_given,
        ROUND(AVG(rating), 2) AS avg_rating_given
    FROM reviews
    WHERE reviewer_id = :user_id  -- Параметр: ID пользователя
    GROUP BY reviewer_id
)
SELECT 
    us.*,
    COALESCE(ds.total_driven_trips, 0) AS total_driven_trips,
    COALESCE(ds.total_passengers_driven, 0) AS total_passengers_driven,
    COALESCE(ds.total_earnings, 0) AS total_earnings,
    COALESCE(ds.avg_occupancy_driver, 0) AS avg_occupancy_driver,
    COALESCE(ps.total_booked_trips, 0) AS total_booked_trips,
    COALESCE(ps.total_seats_booked, 0) AS total_seats_booked,
    COALESCE(ps.total_spent, 0) AS total_spent,
    COALESCE(ps.avg_passenger_rating, 0) AS avg_passenger_rating,
    COALESCE(rs.total_reviews_given, 0) AS total_reviews_given,
    COALESCE(rs.avg_rating_given, 0) AS avg_rating_given
FROM user_stats us
LEFT JOIN driver_stats ds ON us.user_id = ds.driver_id
LEFT JOIN passenger_stats ps ON us.user_id = ps.passenger_id
LEFT JOIN reviews_stats rs ON us.user_id = rs.reviewer_id;