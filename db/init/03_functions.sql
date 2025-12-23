-- Скалярная функция: расчет общего дохода водителя
CREATE OR REPLACE FUNCTION calculate_driver_earnings(
    p_driver_id INTEGER,
    p_start_date DATE DEFAULT NULL,
    p_end_date DATE DEFAULT NULL
)
RETURNS DECIMAL(10,2) AS $$
DECLARE
    total_earnings DECIMAL(10,2);
BEGIN
    SELECT COALESCE(SUM(p.amount), 0) INTO total_earnings
    FROM payments p
    JOIN bookings b ON p.booking_id = b.booking_id
    JOIN trips t ON b.trip_id = t.trip_id
    WHERE t.driver_id = p_driver_id
        AND p.payment_status = 'completed'
        AND (p_start_date IS NULL OR p.paid_at >= p_start_date)
        AND (p_end_date IS NULL OR p.paid_at <= p_end_date + INTERVAL '1 day');
    
    RETURN total_earnings;
END;
$$ LANGUAGE plpgsql;

-- Скалярная функция: расчет заполняемости поездки
CREATE OR REPLACE FUNCTION calculate_trip_occupancy(p_trip_id INTEGER)
RETURNS DECIMAL(5,2) AS $$
DECLARE
    v_total_booked INTEGER;
    v_total_seats INTEGER;
    v_occupancy DECIMAL(5,2);
BEGIN
    -- Получаем общее количество забронированных мест (используем псевдоним для переменной)
    SELECT COALESCE(SUM(seats_booked), 0) INTO v_total_booked
    FROM bookings
    WHERE trip_id = p_trip_id 
        AND booking_status IN ('confirmed', 'completed');
    
    -- Получаем общее количество мест в поездке
    SELECT trips.total_seats INTO v_total_seats
    FROM trips
    WHERE trip_id = p_trip_id;
    
    -- Рассчитываем процент заполнения
    IF v_total_seats > 0 THEN
        v_occupancy = (v_total_booked::DECIMAL / v_total_seats::DECIMAL) * 100;
    ELSE
        v_occupancy = 0;
    END IF;
    
    RETURN v_occupancy;
END;
$$ LANGUAGE plpgsql;

-- Скалярная функция: проверка возможности отмены бронирования
CREATE OR REPLACE FUNCTION can_cancel_booking(p_booking_id INTEGER)
RETURNS BOOLEAN AS $$
DECLARE
    v_trip_departure TIMESTAMP WITHOUT TIME ZONE;
    v_current_time TIMESTAMP WITHOUT TIME ZONE := NOW()::timestamp;
BEGIN
    -- Получаем время отправления поездки
    SELECT t.departure_time INTO v_trip_departure
    FROM trips t
    JOIN bookings b ON t.trip_id = b.trip_id
    WHERE b.booking_id = p_booking_id;
    
    -- Можно отменить, если до отправления больше 2 часов
    RETURN (v_trip_departure - v_current_time) > INTERVAL '2 hours';
END;
$$ LANGUAGE plpgsql;

-- Табличная функция: популярные маршруты
-- Исправленная версия функции get_popular_routes
CREATE OR REPLACE FUNCTION get_popular_routes(
    limit_count INTEGER DEFAULT 10,
    days_back INTEGER DEFAULT 30
)
RETURNS TABLE (
    route_id INTEGER,
    start_city VARCHAR(100),
    end_city VARCHAR(100),
    total_trips BIGINT,
    total_passengers BIGINT,
    avg_price DECIMAL(10,2),
    popularity_rank BIGINT
) AS $$
BEGIN
    RETURN QUERY
    WITH route_stats AS (
        SELECT 
            a1.city as start_city,
            a2.city as end_city,
            COUNT(DISTINCT t.trip_id) as total_trips,
            COALESCE(COUNT(b.booking_id), 0) as total_passengers,
            COALESCE(AVG(t.price_per_seat), 0) as avg_price
        FROM trips t
        JOIN addresses a1 ON t.start_address_id = a1.address_id
        JOIN addresses a2 ON t.end_address_id = a2.address_id
        LEFT JOIN bookings b ON t.trip_id = b.trip_id 
            AND b.booking_status IN ('confirmed', 'completed')
        WHERE t.departure_time >= CURRENT_DATE - (days_back || ' days')::INTERVAL
            AND t.trip_status = 'completed'
        GROUP BY a1.city, a2.city
    )
    SELECT 
        ROW_NUMBER() OVER (ORDER BY rs.total_trips DESC, rs.total_passengers DESC)::INTEGER as route_id,
        rs.start_city,
        rs.end_city,
        rs.total_trips,
        rs.total_passengers,
        rs.avg_price,
        RANK() OVER (ORDER BY rs.total_trips DESC)::BIGINT as popularity_rank
    FROM route_stats rs
    ORDER BY rs.total_trips DESC, rs.total_passengers DESC
    LIMIT limit_count;
END;
$$ LANGUAGE plpgsql;

-- Табличная функция: статистика по водителю
CREATE OR REPLACE FUNCTION get_driver_statistics(
    p_driver_id INTEGER,
    p_start_date DATE DEFAULT NULL,
    p_end_date DATE DEFAULT NULL
)
RETURNS TABLE (
    total_trips BIGINT,
    completed_trips BIGINT,
    cancelled_trips BIGINT,
    total_passengers BIGINT,
    total_earnings DECIMAL(10,2),
    avg_rating DECIMAL(3,2),
    avg_occupancy DECIMAL(5,2)
) AS $$
BEGIN
    RETURN QUERY
    WITH driver_stats AS (
        SELECT 
            COUNT(DISTINCT t.trip_id) as total_trips,
            COUNT(DISTINCT CASE WHEN t.trip_status = 'completed' THEN t.trip_id END) as completed_trips,
            COUNT(DISTINCT CASE WHEN t.trip_status = 'cancelled' THEN t.trip_id END) as cancelled_trips,
            COALESCE(SUM(b.seats_booked), 0) as total_passengers,
            COALESCE(SUM(p.amount), 0) as total_earnings
        FROM trips t
        LEFT JOIN bookings b ON t.trip_id = b.trip_id 
            AND b.booking_status IN ('confirmed', 'completed')
        LEFT JOIN payments p ON b.booking_id = p.booking_id 
            AND p.payment_status = 'completed'
        WHERE t.driver_id = p_driver_id
            AND (p_start_date IS NULL OR t.departure_time >= p_start_date)
            AND (p_end_date IS NULL OR t.departure_time <= p_end_date + INTERVAL '1 day')
    ),
    rating_stats AS (
        SELECT 
            AVG(r.rating) as avg_rating
        FROM reviews r
        WHERE r.reviewed_user_id = p_driver_id
            AND r.role = 'driver'
    ),
    occupancy_stats AS (
        SELECT 
            AVG(
                (t.total_seats - t.available_seats)::DECIMAL / 
                NULLIF(t.total_seats, 0)::DECIMAL * 100
            ) as avg_occupancy
        FROM trips t
        WHERE t.driver_id = p_driver_id
            AND t.trip_status = 'completed'
            AND (p_start_date IS NULL OR t.departure_time >= p_start_date)
            AND (p_end_date IS NULL OR t.departure_time <= p_end_date + INTERVAL '1 day')
    )
    SELECT 
        ds.total_trips,
        ds.completed_trips,
        ds.cancelled_trips,
        ds.total_passengers,
        ds.total_earnings,
        COALESCE(rs.avg_rating, 0) as avg_rating,
        COALESCE(os.avg_occupancy, 0) as avg_occupancy
    FROM driver_stats ds
    CROSS JOIN rating_stats rs
    CROSS JOIN occupancy_stats os;
END;
$$ LANGUAGE plpgsql;

-- Табличная функция: ежемесячный отчет по доходам
CREATE OR REPLACE FUNCTION get_monthly_earnings_report(
    p_year INTEGER DEFAULT EXTRACT(YEAR FROM CURRENT_DATE)
)
RETURNS TABLE (
    month_number INTEGER,
    month_name TEXT,
    total_trips BIGINT,
    total_bookings BIGINT,
    total_earnings DECIMAL(10,2),
    avg_booking_value DECIMAL(10,2)
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        EXTRACT(MONTH FROM t.departure_time)::INTEGER as month_number,
        TRIM(TO_CHAR(t.departure_time, 'Month')) as month_name,
        COUNT(DISTINCT t.trip_id) as total_trips,
        COUNT(DISTINCT b.booking_id) as total_bookings,
        COALESCE(SUM(p.amount), 0) as total_earnings,
        COALESCE(AVG(p.amount), 0) as avg_booking_value
    FROM trips t
    LEFT JOIN bookings b ON t.trip_id = b.trip_id 
        AND b.booking_status IN ('confirmed', 'completed')
    LEFT JOIN payments p ON b.booking_id = p.booking_id 
        AND p.payment_status = 'completed'
    WHERE EXTRACT(YEAR FROM t.departure_time) = p_year
        AND t.trip_status = 'completed'
    GROUP BY EXTRACT(MONTH FROM t.departure_time), TRIM(TO_CHAR(t.departure_time, 'Month'))
    ORDER BY month_number;
END;
$$ LANGUAGE plpgsql;