USE attendance_system;

CREATE TABLE IF NOT EXISTS attendance_settings (
    id INT PRIMARY KEY,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);

INSERT INTO attendance_settings (id, start_time, end_time)
VALUES (1, '09:00:00', '16:10:00')
ON DUPLICATE KEY UPDATE
    start_time = VALUES(start_time),
    end_time = VALUES(end_time);

ALTER TABLE attendance
MODIFY status VARCHAR(20) DEFAULT 'PENDING';
