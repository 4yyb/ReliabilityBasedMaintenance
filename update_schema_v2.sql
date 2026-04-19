-- Update Schema v2: Add last_failure_date column
-- Run this if you have an existing database

USE predictiveMaintenance;

-- Add last_failure_date column if it doesn't exist
ALTER TABLE reliability_analysis
ADD COLUMN IF NOT EXISTS last_failure_date DATETIME DEFAULT NULL
COMMENT 'Tanggal kerusakan terakhir dari data Excel';

-- For MySQL versions that don't support IF NOT EXISTS in ADD COLUMN:
-- ALTER TABLE reliability_analysis ADD COLUMN last_failure_date DATETIME DEFAULT NULL;
