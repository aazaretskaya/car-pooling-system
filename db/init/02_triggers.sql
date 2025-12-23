-- Триггер для автоматического обновления updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Триггер для таблицы users
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Триггер для таблицы user_profiles
CREATE TRIGGER update_user_profiles_updated_at
    BEFORE UPDATE ON user_profiles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Триггер для аудита таблицы users
CREATE OR REPLACE FUNCTION audit_users_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
        VALUES ('users', OLD.user_id, 'DELETE', row_to_json(OLD), NULL);
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ('users', NEW.user_id, 'UPDATE', row_to_json(OLD), row_to_json(NEW), NEW.user_id);
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
        VALUES ('users', NEW.user_id, 'INSERT', row_to_json(NEW), NEW.user_id);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

CREATE TRIGGER audit_users_trigger
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW
    EXECUTE FUNCTION audit_users_changes();

-- Триггер для аудита таблицы user_profiles
CREATE OR REPLACE FUNCTION audit_user_profiles_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
        VALUES ('user_profiles', OLD.profile_id, 'DELETE', row_to_json(OLD), OLD.user_id);  -- changed_by = OLD.user_id
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ('user_profiles', NEW.profile_id, 'UPDATE', row_to_json(OLD), row_to_json(NEW), NEW.user_id);  -- changed_by = NEW.user_id
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
        VALUES ('user_profiles', NEW.profile_id, 'INSERT', row_to_json(NEW), NEW.user_id);  -- changed_by = NEW.user_id
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

CREATE TRIGGER audit_user_profiles_trigger
    AFTER INSERT OR UPDATE OR DELETE ON user_profiles
    FOR EACH ROW
    EXECUTE FUNCTION audit_user_profiles_changes();


-- Триггеры для таблицы cars
CREATE TRIGGER update_cars_updated_at
    BEFORE UPDATE ON cars
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Триггер для аудита таблицы cars
CREATE OR REPLACE FUNCTION audit_cars_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
        VALUES ('cars', OLD.car_id, 'DELETE', row_to_json(OLD), OLD.user_id);
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ('cars', NEW.car_id, 'UPDATE', row_to_json(OLD), row_to_json(NEW), NEW.user_id);
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
        VALUES ('cars', NEW.car_id, 'INSERT', row_to_json(NEW), NEW.user_id);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

CREATE TRIGGER audit_cars_trigger
    AFTER INSERT OR UPDATE OR DELETE ON cars
    FOR EACH ROW
    EXECUTE FUNCTION audit_cars_changes();

-- 1. Сначала создаем ФУНКЦИЮ триггера
CREATE OR REPLACE FUNCTION audit_addresses_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
        VALUES ('addresses', OLD.address_id, 'DELETE', row_to_json(OLD), OLD.user_id);
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ('addresses', NEW.address_id, 'UPDATE', row_to_json(OLD), row_to_json(NEW), NEW.user_id);
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
        VALUES ('addresses', NEW.address_id, 'INSERT', row_to_json(NEW), NEW.user_id);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

-- 2. Затем создаем ТРИГГЕР, который вызывает эту функцию
CREATE TRIGGER audit_addresses_trigger
    AFTER INSERT OR UPDATE OR DELETE ON addresses
    FOR EACH ROW
    EXECUTE FUNCTION audit_addresses_changes(); -- Важно: EXECUTE FUNCTION (а не EXECUTE PROCEDURE)

-- Триггер для автоматического обновления updated_at в trips
CREATE TRIGGER update_trips_updated_at
    BEFORE UPDATE ON trips
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Триггер для аудита таблицы trips
CREATE OR REPLACE FUNCTION audit_trips_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
        VALUES ('trips', OLD.trip_id, 'DELETE', row_to_json(OLD), OLD.driver_id);
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ('trips', NEW.trip_id, 'UPDATE', row_to_json(OLD), row_to_json(NEW), NEW.driver_id);
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
        VALUES ('trips', NEW.trip_id, 'INSERT', row_to_json(NEW), NEW.driver_id);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

CREATE TRIGGER audit_trips_trigger
    AFTER INSERT OR UPDATE OR DELETE ON trips
    FOR EACH ROW
    EXECUTE FUNCTION audit_trips_changes();

-- Триггер для автоматического обновления updated_at в bookings
CREATE TRIGGER update_bookings_updated_at
    BEFORE UPDATE ON bookings
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Триггер для аудита таблицы bookings
CREATE OR REPLACE FUNCTION audit_bookings_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
        VALUES ('bookings', OLD.booking_id, 'DELETE', row_to_json(OLD), OLD.passenger_id);
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ('bookings', NEW.booking_id, 'UPDATE', row_to_json(OLD), row_to_json(NEW), NEW.passenger_id);
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
        VALUES ('bookings', NEW.booking_id, 'INSERT', row_to_json(NEW), NEW.passenger_id);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

CREATE TRIGGER audit_bookings_trigger
    AFTER INSERT OR UPDATE OR DELETE ON bookings
    FOR EACH ROW
    EXECUTE FUNCTION audit_bookings_changes();

-- Триггер для автоматического обновления available_seats при бронировании
CREATE OR REPLACE FUNCTION update_available_seats()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'INSERT') THEN
        UPDATE trips 
        SET available_seats = available_seats - NEW.seats_booked,
            updated_at = CURRENT_TIMESTAMP
        WHERE trip_id = NEW.trip_id;
        
    ELSIF (TG_OP = 'DELETE') THEN
        UPDATE trips 
        SET available_seats = available_seats + OLD.seats_booked,
            updated_at = CURRENT_TIMESTAMP
        WHERE trip_id = OLD.trip_id;
        
    ELSIF (TG_OP = 'UPDATE') THEN
        UPDATE trips 
        SET available_seats = available_seats + OLD.seats_booked - NEW.seats_booked,
            updated_at = CURRENT_TIMESTAMP
        WHERE trip_id = NEW.trip_id;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_seats_trigger
    AFTER INSERT OR UPDATE OR DELETE ON bookings
    FOR EACH ROW
    EXECUTE FUNCTION update_available_seats();

-- Триггер для проверки доступности мест перед бронированием
CREATE OR REPLACE FUNCTION check_seat_availability()
RETURNS TRIGGER AS $$
DECLARE
    current_available INTEGER;
BEGIN
    SELECT available_seats INTO current_available
    FROM trips WHERE trip_id = NEW.trip_id;
    
    IF current_available < NEW.seats_booked THEN
        RAISE EXCEPTION 'Not enough available seats. Requested: %, Available: %', 
                        NEW.seats_booked, current_available;
    END IF;
    
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER check_seats_before_booking
    BEFORE INSERT OR UPDATE OF seats_booked ON bookings
    FOR EACH ROW
    EXECUTE FUNCTION check_seat_availability();

-- Триггер для автоматического обновления рейтинга пользователя
CREATE OR REPLACE FUNCTION update_user_rating()
RETURNS TRIGGER AS $$
DECLARE
    avg_rating DECIMAL(3,2);
BEGIN
    -- Рассчитываем средний рейтинг для reviewed_user_id
    SELECT AVG(rating::DECIMAL) INTO avg_rating
    FROM reviews 
    WHERE reviewed_user_id = NEW.reviewed_user_id;
    
    -- Обновляем рейтинг в профиле пользователя
    UPDATE user_profiles 
    SET rating = COALESCE(avg_rating, 0),
        updated_at = CURRENT_TIMESTAMP
    WHERE user_id = NEW.reviewed_user_id;
    
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_rating_trigger
    AFTER INSERT OR UPDATE OF rating ON reviews
    FOR EACH ROW
    EXECUTE FUNCTION update_user_rating();

-- Триггер для обновления счетчика поездок
CREATE OR REPLACE FUNCTION update_trip_count()
RETURNS TRIGGER AS $$
BEGIN
    -- Для водителя
    UPDATE user_profiles 
    SET total_trips = total_trips + 1,
        updated_at = CURRENT_TIMESTAMP
    WHERE user_id = NEW.driver_id;
    
    -- Для пассажиров этой поездки
    UPDATE user_profiles up
    SET total_trips = total_trips + 1,
        updated_at = CURRENT_TIMESTAMP
    FROM bookings b
    WHERE b.trip_id = NEW.trip_id 
        AND up.user_id = b.passenger_id
        AND NEW.trip_status = 'completed';
    
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_trip_count_trigger
    AFTER UPDATE OF trip_status ON trips
    FOR EACH ROW
    WHEN (NEW.trip_status = 'completed' AND OLD.trip_status != 'completed')
    EXECUTE FUNCTION update_trip_count();