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
