-- Сложный запрос с JOIN, агрегатами и подзапросами
-- Возвращает топ-10 самых популярных маршрутов за последние 30 дней
SELECT 
    CONCAT(a1.city, ' → ', a2.city) AS route,
    a1.city AS start_city,
    a2.city AS end_city,
    COUNT(DISTINCT t.trip_id) AS total_trips,
    COUNT(b.booking_id) AS total_passengers,
    ROUND(AVG(t.price_per_seat), 2) AS avg_price,
    ROUND(
        (COUNT(b.booking_id)::DECIMAL / 
        NULLIF(SUM(t.total_seats - t.available_seats), 0) * 100), 2
    ) AS avg_occupancy_percent,
    -- Подзапрос для расчета средней оценки маршрута
    (
        SELECT ROUND(AVG(r.rating), 2)
        FROM reviews r
        WHERE r.trip_id IN (
            SELECT t2.trip_id 
            FROM trips t2 
            WHERE t2.start_address_id = a1.address_id 
                AND t2.end_address_id = a2.address_id
        )
    ) AS avg_route_rating
FROM trips t
INNER JOIN addresses a1 ON t.start_address_id = a1.address_id
INNER JOIN addresses a2 ON t.end_address_id = a2.address_id
LEFT JOIN bookings b ON t.trip_id = b.trip_id 
    AND b.booking_status IN ('confirmed', 'completed')
WHERE t.departure_time >= CURRENT_DATE - INTERVAL '30 days'
    AND t.trip_status = 'completed'
GROUP BY a1.city, a2.city, a1.address_id, a2.address_id
HAVING COUNT(DISTINCT t.trip_id) >= 2  -- Маршруты с минимум 2 поездками
ORDER BY total_trips DESC, total_passengers DESC
LIMIT 10;