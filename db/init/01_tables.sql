-- Создание таблицы Users (ключевая сущность)
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    is_driver BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT email_format_check CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'),
    CONSTRAINT phone_check CHECK (phone ~* '^\+?[1-9]\d{1,14}$' OR phone IS NULL)
);

-- Создание таблицы User_profiles (1:1 связь)
CREATE TABLE user_profiles (
    profile_id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE,
    avatar_url TEXT,
    bio TEXT,
    rating DECIMAL(3,2) DEFAULT 0.00,
    total_trips INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_profile_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT rating_check CHECK (rating >= 0 AND rating <= 5),
    CONSTRAINT dob_check CHECK (date_of_birth < CURRENT_DATE - INTERVAL '18 years')
);

-- Создание таблицы для аудита (обязательная)
CREATE TABLE audit_log (
    log_id SERIAL PRIMARY KEY,
    table_name VARCHAR(50) NOT NULL,
    record_id INTEGER NOT NULL,
    action VARCHAR(10) NOT NULL CHECK (action IN ('INSERT', 'UPDATE', 'DELETE')),
    old_values JSONB,
    new_values JSONB,
    changed_by INTEGER,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_user
        FOREIGN KEY (changed_by)
        REFERENCES users(user_id)
        ON DELETE SET NULL
);

-- Создание таблицы для ошибок импорта
CREATE TABLE import_errors (
    error_id SERIAL PRIMARY KEY,
    file_name VARCHAR(255) NOT NULL,
    row_data JSONB NOT NULL,
    error_message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание таблицы Cars (машины водителей)
CREATE TABLE cars (
    car_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    make VARCHAR(50) NOT NULL,
    model VARCHAR(50) NOT NULL,
    year INTEGER NOT NULL,
    license_plate VARCHAR(20) UNIQUE NOT NULL,
    color VARCHAR(30),
    capacity INTEGER NOT NULL CHECK (capacity >= 2 AND capacity <= 8),
    comfort_level VARCHAR(20) CHECK (comfort_level IN ('economy', 'comfort', 'business', 'luxury')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_car_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT year_check CHECK (year >= 2000 AND year <= EXTRACT(YEAR FROM CURRENT_DATE) + 1)
);

-- Создание таблицы Addresses (адреса для поездок)
CREATE TABLE addresses (
    address_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    address_type VARCHAR(20) CHECK (address_type IN ('home', 'work', 'frequent', 'other')),
    country VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    street VARCHAR(200) NOT NULL,
    building VARCHAR(20),
    apartment VARCHAR(20),
    postal_code VARCHAR(20),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_address_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT coordinates_check CHECK (
        (latitude IS NULL AND longitude IS NULL) OR
        (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)
    )
);

-- Создание таблицы Trips (поездки - основная сущность)
CREATE TABLE trips (
    trip_id SERIAL PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    car_id INTEGER NOT NULL,
    start_address_id INTEGER NOT NULL,
    end_address_id INTEGER NOT NULL,
    departure_time TIMESTAMP NOT NULL,
    estimated_arrival_time TIMESTAMP NOT NULL,
    price_per_seat DECIMAL(10, 2) NOT NULL CHECK (price_per_seat >= 0),
    available_seats INTEGER NOT NULL CHECK (available_seats >= 0 AND available_seats <= 8),
    total_seats INTEGER NOT NULL CHECK (total_seats >= 1 AND total_seats <= 8),
    trip_status VARCHAR(20) DEFAULT 'scheduled' 
        CHECK (trip_status IN ('scheduled', 'active', 'completed', 'cancelled')),
    description TEXT,
    rules TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_trip_driver
        FOREIGN KEY (driver_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_trip_car
        FOREIGN KEY (car_id)
        REFERENCES cars(car_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_trip_start_address
        FOREIGN KEY (start_address_id)
        REFERENCES addresses(address_id),
    CONSTRAINT fk_trip_end_address
        FOREIGN KEY (end_address_id)
        REFERENCES addresses(address_id),
    CONSTRAINT time_check CHECK (estimated_arrival_time > departure_time),
    CONSTRAINT seats_check CHECK (available_seats <= total_seats),
    CONSTRAINT different_addresses CHECK (start_address_id != end_address_id)
);

-- Создание таблицы Bookings (бронирования - транзакционная, 5000+ записей)
CREATE TABLE bookings (
    booking_id SERIAL PRIMARY KEY,
    trip_id INTEGER NOT NULL,
    passenger_id INTEGER NOT NULL,
    seats_booked INTEGER NOT NULL CHECK (seats_booked >= 1),
    total_price DECIMAL(10, 2) NOT NULL CHECK (total_price >= 0),
    booking_status VARCHAR(20) DEFAULT 'confirmed' 
        CHECK (booking_status IN ('pending', 'confirmed', 'cancelled', 'completed')),
    special_requests TEXT,
    booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    cancelled_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_booking_trip
        FOREIGN KEY (trip_id)
        REFERENCES trips(trip_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_booking_passenger
        FOREIGN KEY (passenger_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT unique_passenger_per_trip UNIQUE (trip_id, passenger_id)
);

-- Создание таблицы Payments (платежи)
CREATE TABLE payments (
    payment_id SERIAL PRIMARY KEY,
    booking_id INTEGER NOT NULL,
    amount DECIMAL(10, 2) NOT NULL CHECK (amount >= 0),
    payment_method VARCHAR(30) NOT NULL 
        CHECK (payment_method IN ('card', 'cash', 'bank_transfer', 'digital_wallet')),
    payment_status VARCHAR(20) DEFAULT 'pending'
        CHECK (payment_status IN ('pending', 'processing', 'completed', 'failed', 'refunded')),
    transaction_id VARCHAR(100) UNIQUE,
    payer_id INTEGER NOT NULL,
    recipient_id INTEGER NOT NULL,
    paid_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payment_booking
        FOREIGN KEY (booking_id)
        REFERENCES bookings(booking_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_payment_payer
        FOREIGN KEY (payer_id)
        REFERENCES users(user_id),
    CONSTRAINT fk_payment_recipient
        FOREIGN KEY (recipient_id)
        REFERENCES users(user_id),
    CONSTRAINT different_payer_recipient CHECK (payer_id != recipient_id)
);

-- Создание таблицы Reviews (отзывы - N:M через поездки)
CREATE TABLE reviews (
    review_id SERIAL PRIMARY KEY,
    trip_id INTEGER NOT NULL,
    reviewer_id INTEGER NOT NULL,
    reviewed_user_id INTEGER NOT NULL,
    role VARCHAR(10) CHECK (role IN ('driver', 'passenger')),
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    is_anonymous BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_review_trip
        FOREIGN KEY (trip_id)
        REFERENCES trips(trip_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_review_reviewer
        FOREIGN KEY (reviewer_id)
        REFERENCES users(user_id),
    CONSTRAINT fk_review_reviewed
        FOREIGN KEY (reviewed_user_id)
        REFERENCES users(user_id),
    CONSTRAINT different_reviewer_reviewed CHECK (reviewer_id != reviewed_user_id),
    CONSTRAINT unique_review_per_trip_user UNIQUE (trip_id, reviewer_id, reviewed_user_id)
);