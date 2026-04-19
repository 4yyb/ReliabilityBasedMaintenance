USE dynamic_maintenance_scheduling;

-- Gunakan perintah ini jika tabel sudah ada tapi kolomnya kurang lengkap.
-- Ini akan MENAMBAHKAN kolom baru tanpa menghapus data analisis lama Anda.

-- 1. Menambah kolom failure_threshold_hours (Batas kritis R=30%)
ALTER TABLE reliability_analysis
ADD COLUMN failure_threshold_hours FLOAT COMMENT 'Batas waktu kritis' AFTER mtbf_hours;

-- 2. Menambah kolom snapshot jam jalan & sisa umur
ALTER TABLE reliability_analysis
ADD COLUMN current_running_hours FLOAT AFTER failure_threshold_hours,
ADD COLUMN remaining_life_hours FLOAT AFTER current_running_hours;

-- 3. Menambah status (Active/Archived)
ALTER TABLE reliability_analysis
ADD COLUMN status VARCHAR(50) DEFAULT 'Active' AFTER remaining_life_hours;

-- Jika terjadi error "Duplicate column name", itu berarti kolom sudah ada (aman diabaikan).
