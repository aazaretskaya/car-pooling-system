-- Аналитический отчет по доходам водителей с оконными функциями
SELECT 
    d.user_id,
    u.username,
    up.first_name || ' ' || up.last_name AS driver_name,
    up.rating AS driver_rating,
    COUNT(DISTINCT t.trip_id) AS total_trips,
    COUNT(DISTINCT b.booking_id) AS total_bookings,
    SUM(b.seats_booked) AS total_seats_sold,
    COALESCE(SUM(p.amount), 0) AS total_earnings,
    ROUND(
        COALESCE(SUM(p.amount), 0) / 
        NULLIF(COUNT(DISTINCT t.trip_id), 0), 2
    ) AS avg_earnings_per_trip,
    -- Агрегация с оконной функцией для расчета доли от общего дохода
    ROUND(
        COALESCE(SUM(p.amount), 0) * 100.0 / 
        NULLIF(SUM(SUM(p.amount)) OVER (), 0), 2
    ) AS percent_of_total_earnings,
    -- Ранжирование водителей по доходам
    RANK() OVER (ORDER BY COALESCE(SUM(p.amount), 0) DESC) AS earnings_rank,
    -- Расчет среднего количества мест за поездку через подзапрос
    (
        SELECT ROUND(AVG(seats_sold), 2)
        FROM (
            SELECT t2.driver_id, 
                   COUNT(b2.booking_id) AS seats_sold
            FROM trips t2
            LEFT JOIN bookings b2 ON t2.trip_id = b2.trip_id
            WHERE t2.driver_id = d.user_id
                AND t2.trip_status = 'completed'
                AND b2.booking_status IN ('confirmed', 'completed')
            GROUP BY t2.driver_id, t2.trip_id
        ) AS subquery
        WHERE driver_id = d.user_id
    ) AS avg_seats_per_trip,
    -- Месяц с наибольшими доходами (подзапрос с агрегацией)
    (
        SELECT TO_CHAR(t3.departure_time, 'YYYY-MM')
        FROM trips t3
        LEFT JOIN bookings b3 ON t3.trip_id = b3.trip_id
        LEFT JOIN payments p3 ON b3.booking_id = p3.booking_id
        WHERE t3.driver_id = d.user_id
            AND p3.payment_status = 'completed'
        GROUP BY TO_CHAR(t3.departure_time, 'YYYY-MM')
        ORDER BY SUM(p3.amount) DESC
        LIMIT 1
    ) AS best_month
FROM users u
INNER JOIN user_profiles up ON u.user_id = up.user_id
INNER JOIN trips t ON u.user_id = t.driver_id
LEFT JOIN bookings b ON t.trip_id = b.trip_id 
    AND b.booking_status IN ('confirmed', 'completed')
LEFT JOIN payments p ON b.booking_id = p.booking_id 
    AND p.payment_status = 'completed'
WHERE u.is_driver = TRUE
    AND u.is_active = TRUE
    AND t.trip_status = 'completed'
GROUP BY d.user_id, u.username, up.first_name, up.last_name, up.rating
HAVING COUNT(DISTINCT t.trip_id) >= 1  -- Водители с минимум 1 поездкой
ORDER BY total_earnings DESC, total_trips DESC;