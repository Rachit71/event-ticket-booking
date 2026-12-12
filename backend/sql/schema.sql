CREATE TABLE IF NOT EXISTS users (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 email VARCHAR(254) NOT NULL UNIQUE,
 password_hash VARCHAR(200) NOT NULL,
 role ENUM('customer','admin') NOT NULL DEFAULT 'customer',
 email_verified_at DATETIME NULL DEFAULT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS otp_challenges (
 id CHAR(32) PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 code_hash CHAR(64) NOT NULL,
 purpose ENUM('legacy','verify_email','admin_login') NOT NULL DEFAULT 'legacy',
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 expires_at DATETIME NOT NULL,
 attempts TINYINT UNSIGNED NOT NULL DEFAULT 0,
 consumed BOOLEAN NOT NULL DEFAULT FALSE,
 INDEX(user_id,created_at),
 FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS sessions (
 token_hash CHAR(64) PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 expires_at DATETIME NOT NULL,
 FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS events (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 title VARCHAR(120) NOT NULL,
 city VARCHAR(80) NOT NULL,
 description VARCHAR(1000) NOT NULL,
 starts_at DATETIME NOT NULL,
 capacity SMALLINT UNSIGNED NOT NULL,
 price_paise INT UNSIGNED NOT NULL,
 archived BOOLEAN NOT NULL DEFAULT FALSE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS bookings (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 event_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 seats_json JSON NOT NULL,
 total_paise BIGINT UNSIGNED NOT NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 canceled BOOLEAN NOT NULL DEFAULT FALSE,
 hidden BOOLEAN NOT NULL DEFAULT FALSE,
 FOREIGN KEY(event_id) REFERENCES events(id),
 FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS reserved_seats (
 event_id BIGINT UNSIGNED NOT NULL,
 seat SMALLINT UNSIGNED NOT NULL,
 booking_id BIGINT UNSIGNED NOT NULL,
 PRIMARY KEY(event_id,seat),
 FOREIGN KEY(event_id) REFERENCES events(id),
 FOREIGN KEY(booking_id) REFERENCES bookings(id)
) ENGINE=InnoDB;
-- In Workbench, select your Ticket Desk database first (usually ticket_booking).
-- Additive only: existing shows, bookings, and accounts are not modified.
CREATE TABLE IF NOT EXISTS event_cancellations (
 event_id BIGINT UNSIGNED PRIMARY KEY,
 reason VARCHAR(300) NOT NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(event_id) REFERENCES events(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS cancellation_notices (
 event_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 sent_at DATETIME NULL DEFAULT NULL,
 PRIMARY KEY(event_id,user_id),
 FOREIGN KEY(event_id) REFERENCES event_cancellations(event_id),
 FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
