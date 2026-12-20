CREATE DATABASE IF NOT EXISTS face_attendance CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE face_attendance;

CREATE TABLE IF NOT EXISTS users (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
 full_name VARCHAR(150) NOT NULL,
 student_id VARCHAR(64) NOT NULL UNIQUE,
 class_name VARCHAR(120) NOT NULL,
 email VARCHAR(254) NULL,
 face_embedding JSON NOT NULL COMMENT 'Private SFace embeddings. Never expose via API.',
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attendance (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 attendance_date DATE NOT NULL,
 check_in_time DATETIME NOT NULL,
 status ENUM('Hadir','Terlambat') NOT NULL,
 session_id VARCHAR(64) NOT NULL DEFAULT 'daily',
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_attendance_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
 UNIQUE KEY uq_user_day_session (user_id, attendance_date, session_id),
 INDEX idx_attendance_date (attendance_date),
 INDEX idx_attendance_status (status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS admins (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
 username VARCHAR(80) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attendance_settings (
 id TINYINT UNSIGNED NOT NULL PRIMARY KEY,
 start_time TIME NOT NULL DEFAULT '08:00:00',
 late_time TIME NOT NULL DEFAULT '08:15:00',
 attendance_mode ENUM('daily','session') NOT NULL DEFAULT 'daily',
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;
INSERT IGNORE INTO attendance_settings (id,start_time,late_time,attendance_mode) VALUES (1,'08:00','08:15','daily');
