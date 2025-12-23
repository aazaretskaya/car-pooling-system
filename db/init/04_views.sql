-- Представление 1: Агрегированные данные по пользователям (водителям и пассажирам)
CREATE OR REPLACE VIEW user_statistics AS
SELECT 
    u.user_id,
    u.username,
    u.email,
    u.is_driver,
    up.first_name,
    up.last_name,
    up.rating,
    up.total_trips,
    -- Статистика как водитель
    COALESCE(driver_stats.total_driver_trips, 0) as total_driver_trips,
    COALESCE(driver_stats.driver_earnings, 0) as driver_earnings,
    COALESCE(driver_stats.driver_avg_rating, 0) as driver_avg_rating,
    -- Статистика как пассажир
    COALESCE(passenger_stats.total_passenger_trips, 0) as total_passenger_trips,
    COALESCE(passenger_stats.total_spent, 0) as total_spent,
    COALESCE(passenger_stats.passenger_avg_rating, 0) as passenger_avg_rating
FROM users u
LEFT JOIN user_profiles up ON u.user_id = up.user_id
LEFT JOIN (
    SELECT 
        t.driver_id,
        COUNT(DISTINCT t.trip_id) as total_driver_trips,
        COALESCE(SUM(p.amount), 0) as driver_earnings,
        AVG(r.rating) as driver_avg_rating
    FROM trips t
    LEFT JOIN bookings b ON t.trip_id = b.trip_id
    LEFT JOIN payments p ON b.booking_id = p.booking_id AND p.payment_status = 'completed'
    LEFT JOIN reviews r ON t.trip_id = r.trip_id AND r.role = 'driver'
    WHERE t.trip_status = 'completed'
    GROUP BY t.driver_id
) driver_stats ON u.user_id = driver_stats.driver_id
LEFT JOIN (
    SELECT 
        b.passenger_id,
        COUNT(DISTINCT b.trip_id) as total_passenger_trips,
        COALESCE(SUM(p.amount), 0) as total_spent,
        AVG(r.rating) as passenger_avg_rating
    FROM bookings b
    LEFT JOIN payments p ON b.booking_id = p.booking_id AND p.payment_status = 'completed'
    LEFT JOIN reviews r ON b.trip_id = r.trip_id AND r.role = 'passenger' AND r.reviewer_id != b.passenger_id
    WHERE b.booking_status IN ('confirmed', 'completed')
    GROUP BY b.passenger_id
) passenger_stats ON u.user_id = passenger_stats.passenger_id
WHERE u.is_active = TRUE;

-- Представление 2: Аналитический отчет по поездкам (агрегированные данные)
CREATE OR REPLACE VIEW trip_analytics AS
SELECT 
    t.trip_id,
    t.driver_id,
    u.username as driver_username,
    CONCAT(a1.city, ' -> ', a2.city) as route,
    a1.city as start_city,
    a2.city as end_city,
    t.departure_time,
    t.estimated_arrival_time,
    t.price_per_seat,
    t.total_seats,
    t.available_seats,
    (t.total_seats - t.available_seats) as booked_seats,
    ROUND(((t.total_seats - t.available_seats)::DECIMAL / t.total_seats::DECIMAL * 100), 2) as occupancy_rate,
    t.trip_status,
    COUNT(DISTINCT b.booking_id) as total_bookings,
    COALESCE(SUM(b.seats_booked), 0) as total_passengers,
    COALESCE(SUM(p.amount), 0) as total_earnings,
    AVG(r.rating) as avg_rating,
    COUNT(r.review_id) as review_count
FROM trips t
JOIN users u ON t.driver_id = u.user_id
JOIN addresses a1 ON t.start_address_id = a1.address_id
JOIN addresses a2 ON t.end_address_id = a2.address_id
LEFT JOIN bookings b ON t.trip_id = b.trip_id 
    AND b.booking_status IN ('confirmed', 'completed')
LEFT JOIN payments p ON b.booking_id = p.booking_id 
    AND p.payment_status = 'completed'
LEFT JOIN reviews r ON t.trip_id = r.trip_id
GROUP BY 
    t.trip_id, t.driver_id, u.username, 
    a1.city, a2.city, t.departure_time,
    t.estimated_arrival_time, t.price_per_seat,
    t.total_seats, t.available_seats, t.trip_status;

-- Представление 3: Ежедневный отчет по бронированиям (транзакционные данные)
CREATE OR REPLACE VIEW daily_booking_report AS
SELECT 
    DATE(b.booked_at) as booking_date,
    COUNT(DISTINCT b.booking_id) as total_bookings,
    COUNT(DISTINCT b.passenger_id) as unique_passengers,
    COUNT(DISTINCT t.driver_id) as unique_drivers,
    SUM(b.seats_booked) as total_seats_booked,
    SUM(b.total_price) as total_revenue,
    AVG(b.total_price) as avg_booking_value,
    SUM(CASE WHEN b.booking_status = 'cancelled' THEN 1 ELSE 0 END) as cancelled_bookings,
    ROUND(
        SUM(CASE WHEN b.booking_status = 'cancelled' THEN 1.0 ELSE 0 END) / 
        COUNT(*) * 100, 2
    ) as cancellation_rate
FROM bookings b
JOIN trips t ON b.trip_id = t.trip_id
WHERE b.booked_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(b.booked_at)
ORDER BY booking_date DESC;

-- Представление 4: Рейтинг водителей (для аналитики)
CREATE OR REPLACE VIEW driver_leaderboard AS
SELECT 
    u.user_id,
    u.username,
    up.first_name,
    up.last_name,
    up.rating as current_rating,
    COUNT(DISTINCT t.trip_id) as completed_trips,
    COALESCE(SUM(p.amount), 0) as total_earnings,
    AVG(
        (t.total_seats - t.available_seats)::DECIMAL / 
        NULLIF(t.total_seats, 0)::DECIMAL * 100
    ) as avg_occupancy_rate,
    COUNT(DISTINCT r.review_id) as total_reviews,
    RANK() OVER (ORDER BY up.rating DESC, COUNT(DISTINCT t.trip_id) DESC) as rank_position
FROM users u
JOIN user_profiles up ON u.user_id = up.user_id
LEFT JOIN trips t ON u.user_id = t.driver_id AND t.trip_status = 'completed'
LEFT JOIN bookings b ON t.trip_id = b.trip_id AND b.booking_status IN ('confirmed', 'completed')
LEFT JOIN payments p ON b.booking_id = p.booking_id AND p.payment_status = 'completed'
LEFT JOIN reviews r ON t.trip_id = r.trip_id AND r.role = 'driver'
WHERE u.is_driver = TRUE AND u.is_active = TRUE
GROUP BY u.user_id, u.username, up.first_name, up.last_name, up.rating
ORDER BY rank_position;