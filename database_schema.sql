CREATE DATABASE IF NOT EXISTS predictiveMaintenance;
USE predictiveMaintenance;

-- Tabel untuk menyimpan hasil analisis keandalan (Reliability Analysis)
CREATE TABLE IF NOT EXISTS reliability_analysis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    machine_name VARCHAR(255) NOT NULL,
    line VARCHAR(50) NOT NULL,
    best_distribution VARCHAR(50) DEFAULT NULL,
    
    -- Parameter Distribusi
    weibull_beta FLOAT DEFAULT NULL,
    weibull_eta FLOAT DEFAULT NULL,
    normal_mean FLOAT DEFAULT NULL,
    normal_sd FLOAT DEFAULT NULL,
    lognormal_meanlog FLOAT DEFAULT NULL,
    lognormal_sdlog FLOAT DEFAULT NULL,
    exponential_rate FLOAT DEFAULT NULL,
    
    -- Hasil Perhitungan Kritis
    mtbf_hours FLOAT DEFAULT NULL,
    mttr_hours FLOAT DEFAULT 0 COMMENT 'Mean Time To Repair',
    mttf_hours FLOAT DEFAULT 0 COMMENT 'Mean Time To Failure (MTBF - MTTR)',
    failure_threshold_hours FLOAT DEFAULT NULL COMMENT 'Batas waktu kritis (misal saat R=30%)',
    
    -- Snapshot saat analisis dibuat
    current_running_hours FLOAT DEFAULT NULL,
    remaining_life_hours FLOAT DEFAULT NULL,

    -- Tanggal kerusakan terakhir (untuk referensi perhitungan maintenance)
    last_failure_date DATETIME DEFAULT NULL COMMENT 'Tanggal kerusakan terakhir dari data Excel',

    -- Status
    status VARCHAR(50) DEFAULT 'Active',
    area VARCHAR(100) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- Tabel untuk mencatat jam jalan harian
CREATE TABLE IF NOT EXISTS daily_running_hours (
    id INT AUTO_INCREMENT PRIMARY KEY,
    line VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    running_minutes FLOAT DEFAULT 0,
    running_hours FLOAT DEFAULT 0,
    total_production INT DEFAULT 0,
    
    UNIQUE KEY unique_line_date (line, date)
);

-- Tabel untuk mencatat jam jalan per shift
CREATE TABLE IF NOT EXISTS shift_running_hours (
    id INT AUTO_INCREMENT PRIMARY KEY,
    line VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    shift INT NOT NULL COMMENT '1: 23-07, 2: 07-15, 3: 15-23',
    running_minutes FLOAT DEFAULT 0,
    running_hours FLOAT DEFAULT 0,
    
    UNIQUE KEY unique_line_date_shift (line, date, shift)
);
