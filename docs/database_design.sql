-- ============================================================
-- DATABASE DESIGN: Production Reliability System
-- Predictive Maintenance Application
-- ============================================================
-- For import to dbdesigner.io:
-- 1. Go to https://dbdesigner.io/
-- 2. Create new project
-- 3. Click "Import" → "From SQL"
-- 4. Paste this entire SQL file
-- ============================================================

CREATE DATABASE IF NOT EXISTS `predictiveMaintenance`;
USE `predictiveMaintenance`;

-- ============================================================
-- TABLE 1: reliability_analysis
-- ============================================================
-- Purpose: Menyimpan hasil analisis keandalan untuk setiap mesin
-- Data Source: Output dari R script (analysis.R)
-- Update Frequency: Setiap kali user melakukan analisis baru
-- ============================================================

CREATE TABLE `reliability_analysis` (
    -- ========== PRIMARY KEY ==========
    `id` INT(11) NOT NULL AUTO_INCREMENT,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- ========== MACHINE IDENTIFICATION ==========
    `machine_name` VARCHAR(255) NOT NULL COMMENT 'Nama/ID mesin (contoh: Truckloader-01)',
    `line` VARCHAR(50) NOT NULL COMMENT 'Line produksi: Line A, Line B, Line C, Line D',
    `area` VARCHAR(100) DEFAULT NULL COMMENT 'Lokasi/area mesin (contoh: Gudang Utama)',

    -- ========== DISTRIBUTION SELECTION ==========
    `best_distribution` VARCHAR(50) DEFAULT NULL COMMENT 'Distribusi terbaik: weibull|normal|lognormal|exponential',

    -- ========== WEIBULL PARAMETERS ==========
    `weibull_beta` FLOAT DEFAULT NULL COMMENT 'Weibull shape parameter (β) - bentuk kurva',
    `weibull_eta` FLOAT DEFAULT NULL COMMENT 'Weibull scale parameter (η) - skala waktu',

    -- ========== NORMAL PARAMETERS ==========
    `normal_mean` FLOAT DEFAULT NULL COMMENT 'Normal distribution mean (μ)',
    `normal_sd` FLOAT DEFAULT NULL COMMENT 'Normal distribution std deviation (σ)',

    -- ========== LOGNORMAL PARAMETERS ==========
    `lognormal_meanlog` FLOAT DEFAULT NULL COMMENT 'Lognormal mean of logarithm',
    `lognormal_sdlog` FLOAT DEFAULT NULL COMMENT 'Lognormal std dev of logarithm',

    -- ========== EXPONENTIAL PARAMETERS ==========
    `exponential_rate` FLOAT DEFAULT NULL COMMENT 'Exponential rate parameter (λ)',

    -- ========== TIME METRICS (dalam jam) ==========
    `mtbf_hours` FLOAT DEFAULT NULL COMMENT 'Mean Time Between Failures - rata-rata waktu antar kerusakan',
    `mttr_hours` FLOAT DEFAULT 0 COMMENT 'Mean Time To Repair - rata-rata waktu perbaikan',
    `mttf_hours` FLOAT DEFAULT 0 COMMENT 'Mean Time To Failure = MTBF - MTTR',

    -- ========== RELIABILITY THRESHOLDS ==========
    `failure_threshold_hours` FLOAT DEFAULT NULL COMMENT 'Waktu kritis saat R(t) = 30% (perlu maintenance)',
    `current_running_hours` FLOAT DEFAULT NULL COMMENT 'Jam operasi saat analisis dilakukan',
    `remaining_life_hours` FLOAT DEFAULT NULL COMMENT 'RUL: Remaining Useful Life (sisa umur)',

    -- ========== FAILURE TRACKING ==========
    `last_failure_date` DATETIME DEFAULT NULL COMMENT 'Tanggal kerusakan terakhir dari Excel',

    -- ========== STATUS ==========
    `status` VARCHAR(50) DEFAULT 'Active' COMMENT 'Status record: Active atau Archived',

    -- ========== CONSTRAINTS ==========
    PRIMARY KEY (`id`),
    INDEX `idx_machine_line` (`machine_name`, `line`),
    INDEX `idx_line` (`line`),
    INDEX `idx_status` (`status`),
    INDEX `idx_created` (`created_at`)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='Hasil analisis keandalan per mesin - output dari R script';


-- ============================================================
-- TABLE 2: daily_running_hours
-- ============================================================
-- Purpose: Melacak jam operasi harian per line produksi
-- Data Source: Agregasi dari shift_running_hours atau update MQTT
-- Update Frequency: Real-time dari MQTT setiap transisi EMPTY→FULL
-- ============================================================

CREATE TABLE `daily_running_hours` (
    -- ========== PRIMARY KEY ==========
    `id` INT(11) NOT NULL AUTO_INCREMENT,

    -- ========== LINE & DATE ==========
    `line` VARCHAR(50) NOT NULL COMMENT 'Line produksi: Line A, Line B, Line C, Line D',
    `date` DATE NOT NULL COMMENT 'Tanggal record',

    -- ========== RUNNING TIME ==========
    `running_minutes` FLOAT DEFAULT 0 COMMENT 'Total menit operasi hari ini',
    `running_hours` FLOAT DEFAULT 0 COMMENT 'Total jam operasi (running_minutes / 60)',

    -- ========== PRODUCTION ==========
    `total_production` INT(11) DEFAULT 0 COMMENT 'Jumlah produksi hari ini',

    -- ========== CONSTRAINTS ==========
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_line_date` (`line`, `date`),
    INDEX `idx_line` (`line`),
    INDEX `idx_date` (`date`)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='Jam operasi harian agregat per line produksi';


-- ============================================================
-- TABLE 3: shift_running_hours
-- ============================================================
-- Purpose: Melacak jam operasi per shift (3 shift per hari)
-- Data Source: Update langsung dari MQTT service
-- Update Frequency: Real-time setiap transisi EMPTY→FULL
-- ============================================================

CREATE TABLE `shift_running_hours` (
    -- ========== PRIMARY KEY ==========
    `id` INT(11) NOT NULL AUTO_INCREMENT,

    -- ========== LINE, DATE & SHIFT ==========
    `line` VARCHAR(50) NOT NULL COMMENT 'Line produksi: Line A, Line B, Line C, Line D',
    `date` DATE NOT NULL COMMENT 'Tanggal record',
    `shift` INT(11) NOT NULL COMMENT 'Nomor shift: 1=23:00-07:00 (Malam), 2=07:00-15:00 (Pagi), 3=15:00-23:00 (Siang)',

    -- ========== RUNNING TIME ==========
    `running_minutes` FLOAT DEFAULT 0 COMMENT 'Menit operasi shift ini',
    `running_hours` FLOAT DEFAULT 0 COMMENT 'Jam operasi (running_minutes / 60)',

    -- ========== CONSTRAINTS ==========
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_line_date_shift` (`line`, `date`, `shift`),
    INDEX `idx_line` (`line`),
    INDEX `idx_date` (`date`),
    INDEX `idx_shift` (`shift`)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='Jam operasi per shift - detail breakdown dari daily_running_hours';


-- ============================================================
-- VIEWS
-- ============================================================

-- View: Mesin aktif dengan data terbaru
CREATE OR REPLACE VIEW `v_active_machines` AS
SELECT
    ra.id,
    ra.machine_name,
    ra.line,
    ra.area,
    ra.best_distribution,
    ra.mtbf_hours,
    ra.mttr_hours,
    ra.mttf_hours,
    ra.failure_threshold_hours,
    ra.last_failure_date,
    ra.created_at,
    COALESCE(SUM(drh.running_hours), 0) as accumulated_hours_since_failure
FROM reliability_analysis ra
LEFT JOIN daily_running_hours drh
    ON ra.line = drh.line
    AND drh.date >= DATE(ra.last_failure_date)
WHERE ra.status = 'Active'
GROUP BY ra.id;


-- View: Ringkasan harian semua line
CREATE OR REPLACE VIEW `v_daily_summary` AS
SELECT
    date,
    SUM(CASE WHEN line = 'Line A' THEN running_hours ELSE 0 END) as line_a_hours,
    SUM(CASE WHEN line = 'Line B' THEN running_hours ELSE 0 END) as line_b_hours,
    SUM(CASE WHEN line = 'Line C' THEN running_hours ELSE 0 END) as line_c_hours,
    SUM(CASE WHEN line = 'Line D' THEN running_hours ELSE 0 END) as line_d_hours,
    SUM(running_hours) as total_hours
FROM daily_running_hours
GROUP BY date
ORDER BY date DESC;


-- View: Performa per shift
CREATE OR REPLACE VIEW `v_shift_performance` AS
SELECT
    line,
    shift,
    CASE shift
        WHEN 1 THEN '23:00-07:00 (Malam)'
        WHEN 2 THEN '07:00-15:00 (Pagi)'
        WHEN 3 THEN '15:00-23:00 (Siang)'
    END as shift_time,
    COUNT(*) as days_recorded,
    ROUND(AVG(running_hours), 2) as avg_hours,
    ROUND(SUM(running_hours), 2) as total_hours
FROM shift_running_hours
GROUP BY line, shift
ORDER BY line, shift;


-- ============================================================
-- RELATIONSHIP DIAGRAM (Text Visualization)
-- ============================================================
/*
┌─────────────────────────────────────────────────────────────────┐
│                     reliability_analysis                         │
├─────────────────────────────────────────────────────────────────┤
│ PK  id                    INT AUTO_INCREMENT                    │
│     created_at            TIMESTAMP                             │
│     machine_name          VARCHAR(255) NOT NULL                 │
│ FK  line ─────────────────────────────────────────────┐        │
│     area                  VARCHAR(100)                 │        │
│     best_distribution     VARCHAR(50)                  │        │
│     weibull_beta          FLOAT                        │        │
│     weibull_eta           FLOAT                        │        │
│     normal_mean           FLOAT                        │        │
│     normal_sd             FLOAT                        │        │
│     lognormal_meanlog     FLOAT                        │        │
│     lognormal_sdlog       FLOAT                        │        │
│     exponential_rate      FLOAT                        │        │
│     mtbf_hours            FLOAT                        │        │
│     mttr_hours            FLOAT                        │        │
│     mttf_hours            FLOAT                        │        │
│     failure_threshold     FLOAT                        │        │
│     current_running_hrs   FLOAT                        │        │
│     remaining_life_hrs    FLOAT                        │        │
│     last_failure_date ────────────────────────┐       │        │
│     status                VARCHAR(50)          │       │        │
└────────────────────────────────────────────────│───────│────────┘
                                                 │       │
                                                 │       │ (line = line)
                                                 │       │ (date >= last_failure_date)
                                                 │       │
                    ┌────────────────────────────│───────┘
                    │                            │
                    ▼                            │
┌───────────────────────────────────┐           │
│      daily_running_hours          │           │
├───────────────────────────────────┤           │
│ PK  id          INT AUTO_INC      │           │
│ FK  line ◄──────────────────────────────────────┤
│ UK  date        DATE NOT NULL     │◄──────────┘
│     running_minutes FLOAT         │
│     running_hours   FLOAT         │
│     total_production INT          │
│                                   │
│ UNIQUE (line, date)               │
└───────────────────────────────────┘
                    │
                    │ (line = line, date = date)
                    │ AGGREGATES FROM ▼
                    │
┌───────────────────────────────────┐
│      shift_running_hours          │
├───────────────────────────────────┤
│ PK  id          INT AUTO_INC      │
│ FK  line        VARCHAR(50)       │
│ UK  date        DATE NOT NULL     │
│ UK  shift       INT (1,2,3)       │
│     running_minutes FLOAT         │
│     running_hours   FLOAT         │
│                                   │
│ UNIQUE (line, date, shift)        │
└───────────────────────────────────┘

RELATIONSHIP TYPES:
─────────────────────
reliability_analysis  1 ──────< ∞  daily_running_hours
                          (One analysis can have many daily records)

reliability_analysis  1 ──────< ∞  shift_running_hours
                          (One analysis can have many shift records)

daily_running_hours   1 ──────< 3  shift_running_hours
                          (One daily record aggregates 3 shifts)

*/


-- ============================================================
-- SAMPLE DATA
-- ============================================================

-- Insert sample reliability analysis
INSERT INTO reliability_analysis
(machine_name, line, area, best_distribution, weibull_beta, weibull_eta,
 mtbf_hours, mttr_hours, mttf_hours, failure_threshold_hours,
 current_running_hours, remaining_life_hours, last_failure_date, status)
VALUES
('Truckloader-01', 'Line A', 'Gudang Utama', 'weibull', 1.5, 2000.0,
 1800.0, 2.5, 1797.5, 1500.0, 500.0, 1000.0, '2024-01-15 08:30:00', 'Active'),

('Truckloader-02', 'Line B', 'Gudang Utama', 'lognormal', NULL, NULL,
 2200.0, 3.0, 2197.0, 1800.0, 800.0, 1000.0, '2024-01-10 14:00:00', 'Active'),

('Conveyor-01', 'Line C', 'Area Produksi', 'exponential', NULL, NULL,
 1500.0, 1.5, 1498.5, 1200.0, 400.0, 800.0, '2024-01-20 10:00:00', 'Active'),

('Packaging-01', 'Line D', 'Area Packaging', 'weibull', 2.0, 2500.0,
 2300.0, 2.0, 2298.0, 1900.0, 600.0, 1300.0, '2024-01-05 16:30:00', 'Active');


-- Insert sample daily running hours
INSERT INTO daily_running_hours (line, date, running_minutes, running_hours, total_production)
VALUES
('Line A', '2024-02-01', 480, 8.0, 150),
('Line A', '2024-02-02', 450, 7.5, 140),
('Line A', '2024-02-03', 510, 8.5, 160),
('Line B', '2024-02-01', 510, 8.5, 160),
('Line B', '2024-02-02', 420, 7.0, 130),
('Line B', '2024-02-03', 480, 8.0, 145),
('Line C', '2024-02-01', 390, 6.5, 120),
('Line C', '2024-02-02', 480, 8.0, 145),
('Line C', '2024-02-03', 450, 7.5, 138),
('Line D', '2024-02-01', 540, 9.0, 170),
('Line D', '2024-02-02', 360, 6.0, 110),
('Line D', '2024-02-03', 420, 7.0, 130);


-- Insert sample shift running hours
INSERT INTO shift_running_hours (line, date, shift, running_minutes, running_hours)
VALUES
-- Line A - 2024-02-01
('Line A', '2024-02-01', 1, 160, 2.67),
('Line A', '2024-02-01', 2, 180, 3.00),
('Line A', '2024-02-01', 3, 140, 2.33),
-- Line A - 2024-02-02
('Line A', '2024-02-02', 1, 150, 2.50),
('Line A', '2024-02-02', 2, 170, 2.83),
('Line A', '2024-02-02', 3, 130, 2.17),
-- Line B - 2024-02-01
('Line B', '2024-02-01', 1, 170, 2.83),
('Line B', '2024-02-01', 2, 170, 2.83),
('Line B', '2024-02-01', 3, 170, 2.83),
-- Line B - 2024-02-02
('Line B', '2024-02-02', 1, 140, 2.33),
('Line B', '2024-02-02', 2, 150, 2.50),
('Line B', '2024-02-02', 3, 130, 2.17);
