-- Индексы для оптимизации
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_user_profiles_user_id ON user_profiles(user_id);
CREATE INDEX idx_user_profiles_rating ON user_profiles(rating);
CREATE INDEX idx_audit_log_table_record ON audit_log(table_name, record_id);
CREATE INDEX idx_audit_log_changed_at ON audit_log(changed_at DESC);

-- Индексы для таблицы cars
CREATE INDEX idx_cars_user_id ON cars(user_id);
CREATE INDEX idx_cars_make_model ON cars(make, model);
CREATE INDEX idx_cars_license_plate ON cars(license_plate);
CREATE INDEX idx_cars_is_active ON cars(is_active) WHERE is_active = TRUE;

-- Индексы для таблицы addresses
CREATE INDEX idx_addresses_user_id ON addresses(user_id);
CREATE INDEX idx_addresses_city ON addresses(city);
CREATE INDEX idx_addresses_country_city ON addresses(country, city);
CREATE INDEX idx_addresses_coordinates ON addresses(latitude, longitude) WHERE latitude IS NOT NULL AND longitude IS NOT NULL;

-- Индексы для таблицы trips (больше всего запросов будет здесь)
CREATE INDEX idx_trips_driver_id ON trips(driver_id);
CREATE INDEX idx_trips_car_id ON trips(car_id);
CREATE INDEX idx_trips_start_address_id ON trips(start_address_id);
CREATE INDEX idx_trips_end_address_id ON trips(end_address_id);
CREATE INDEX idx_trips_departure_time ON trips(departure_time);
CREATE INDEX idx_trips_trip_status ON trips(trip_status);
CREATE INDEX idx_trips_price_per_seat ON trips(price_per_seat);
CREATE INDEX idx_trips_available_seats ON trips(available_seats) WHERE available_seats > 0;
CREATE INDEX idx_trips_status_departure ON trips(trip_status, departure_time) WHERE trip_status = 'scheduled';
CREATE INDEX idx_trips_completed_dates ON trips(trip_status, departure_time) WHERE trip_status = 'completed';

-- Индексы для таблицы bookings (транзакционная, 5000+ записей)
CREATE INDEX idx_bookings_trip_id ON bookings(trip_id);
CREATE INDEX idx_bookings_passenger_id ON bookings(passenger_id);
CREATE INDEX idx_bookings_booking_status ON bookings(booking_status);
CREATE INDEX idx_bookings_booked_at ON bookings(booked_at DESC);
CREATE INDEX idx_bookings_trip_passenger ON bookings(trip_id, passenger_id);
CREATE INDEX idx_bookings_status_date ON bookings(booking_status, booked_at);

-- Индексы для таблицы payments
CREATE INDEX idx_payments_booking_id ON payments(booking_id);
CREATE INDEX idx_payments_payer_id ON payments(payer_id);
CREATE INDEX idx_payments_recipient_id ON payments(recipient_id);
CREATE INDEX idx_payments_payment_status ON payments(payment_status);
CREATE INDEX idx_payments_paid_at ON payments(paid_at DESC);
CREATE INDEX idx_payments_transaction_id ON payments(transaction_id) WHERE transaction_id IS NOT NULL;

-- Индексы для таблицы reviews
CREATE INDEX idx_reviews_trip_id ON reviews(trip_id);
CREATE INDEX idx_reviews_reviewer_id ON reviews(reviewer_id);
CREATE INDEX idx_reviews_reviewed_user_id ON reviews(reviewed_user_id);
CREATE INDEX idx_reviews_rating ON reviews(rating);
CREATE INDEX idx_reviews_created_at ON reviews(created_at DESC);
CREATE INDEX idx_reviews_trip_reviewed_user ON reviews(trip_id, reviewed_user_id);

-- Составные индексы для часто используемых запросов
CREATE INDEX idx_trips_search ON trips(departure_time, start_address_id, end_address_id, price_per_seat, available_seats);
CREATE INDEX idx_bookings_search ON bookings(passenger_id, booking_status, booked_at);
CREATE INDEX idx_payments_search ON payments(payment_status, paid_at, amount);

-- Индекс для полнотекстового поиска в описаниях поездок (опционально)
CREATE INDEX idx_trips_description_gin ON trips USING gin(to_tsvector('russian', description));
