CREATE DATABASE IF NOT EXISTS cricket_academy
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE cricket_academy;

CREATE TABLE IF NOT EXISTS users (
  user_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(100) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('admin', 'coach', 'player') NOT NULL DEFAULT 'admin',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS players (
  player_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  date_of_birth DATE NOT NULL,
  gender VARCHAR(10) NOT NULL,
  phone VARCHAR(15) NOT NULL UNIQUE,
  email VARCHAR(100) UNIQUE,
  address VARCHAR(255),
  joining_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  playing_role VARCHAR(30) NOT NULL,
  batting_style VARCHAR(30),
  bowling_style VARCHAR(50)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS coaches (
  coach_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  phone VARCHAR(15) NOT NULL UNIQUE,
  email VARCHAR(100) UNIQUE,
  specialization VARCHAR(100) NOT NULL,
  experience INT NOT NULL DEFAULT 0,
  joining_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS matches (
  match_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  coach_id INT,
  match_date DATE NOT NULL,
  opponent VARCHAR(100) NOT NULL,
  venue VARCHAR(150) NOT NULL,
  match_type VARCHAR(20) NOT NULL,
  result VARCHAR(30) NOT NULL,
  score VARCHAR(30),
  opponent_score VARCHAR(30),
  CONSTRAINT fk_matches_coach FOREIGN KEY (coach_id)
    REFERENCES coaches(coach_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS performances (
  performance_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  player_id INT NOT NULL,
  coach_id INT,
  match_id INT NOT NULL,
  runs_scored INT NOT NULL DEFAULT 0,
  balls_faced INT NOT NULL DEFAULT 0,
  strike_rate DECIMAL(6,2) NOT NULL DEFAULT 0,
  sixes INT NOT NULL DEFAULT 0,
  fours INT NOT NULL DEFAULT 0,
  overs_bowled DECIMAL(4,1) NOT NULL DEFAULT 0,
  wickets INT NOT NULL DEFAULT 0,
  maidens INT NOT NULL DEFAULT 0,
  CONSTRAINT fk_performances_player FOREIGN KEY (player_id)
    REFERENCES players(player_id),
  CONSTRAINT fk_performances_coach FOREIGN KEY (coach_id)
    REFERENCES coaches(coach_id) ON DELETE SET NULL,
  CONSTRAINT fk_performances_match FOREIGN KEY (match_id)
    REFERENCES matches(match_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS training_schedules (
  training_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  coach_id INT NOT NULL,
  training_day DATE NOT NULL,
  strtime TIME NOT NULL,
  end_time TIME NOT NULL,
  training_type VARCHAR(50) NOT NULL,
  venue VARCHAR(150) NOT NULL,
  description VARCHAR(255),
  CONSTRAINT fk_training_coach FOREIGN KEY (coach_id)
    REFERENCES coaches(coach_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
  payment_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  player_id INT NOT NULL,
  payment_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  amount DECIMAL(10,2) NOT NULL,
  payment_type VARCHAR(30) NOT NULL,
  payment_method VARCHAR(30) NOT NULL,
  transaction_id VARCHAR(100) UNIQUE,
  payment_status VARCHAR(20) NOT NULL DEFAULT 'Paid',
  CONSTRAINT fk_payments_player FOREIGN KEY (player_id)
    REFERENCES players(player_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS feedback (
  feedback_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  player_id INT NOT NULL,
  feedback_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  rating TINYINT NOT NULL,
  comments VARCHAR(500),
  CONSTRAINT chk_feedback_rating CHECK (rating BETWEEN 1 AND 5),
  CONSTRAINT fk_feedback_player FOREIGN KEY (player_id)
    REFERENCES players(player_id)
) ENGINE=InnoDB;
