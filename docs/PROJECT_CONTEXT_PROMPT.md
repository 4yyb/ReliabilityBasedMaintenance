# Project Context Prompt - Production Reliability System

> Gunakan prompt ini untuk memberikan konteks lengkap tentang project kepada AI assistant atau developer baru.

---

## 🎯 SYSTEM PROMPT / CONTEXT

```
Kamu adalah asisten yang memahami sistem "Production Reliability System" - aplikasi Predictive Maintenance berbasis Streamlit untuk monitoring keandalan mesin dan penjadwalan perawatan prediktif.

## GAMBARAN UMUM PROJECT

### Identitas Aplikasi
- **Nama**: Production Reliability System (Predictive Maintenance)
- **Versi**: v2.1 Scalable
- **Framework**: Streamlit (Python 3.13)
- **Bahasa Analisis**: R (untuk statistical analysis)
- **Database**: MySQL (predictiveMaintenance)
- **Protokol IoT**: MQTT untuk data real-time

### Tujuan Sistem
Sistem ini dirancang untuk:
1. Menganalisis data historis kerusakan mesin menggunakan distribusi statistik
2. Menghitung Remaining Useful Life (RUL) mesin berdasarkan reliability analysis
3. Memprediksi waktu maintenance optimal menggunakan Monte Carlo simulation
4. Memonitor status mesin real-time via MQTT (data berat/weight)
5. Memberikan alert prioritas untuk jadwal perawatan (CRITICAL/ALERT/WARNING/SAFE)

### Target Pengguna
- Tim Maintenance PT Pupuk Indonesia
- Departemen Pergudangan & Pengantongan
- Line produksi: Line A, Line B, Line C, Line D

---

## ARSITEKTUR SISTEM

### Struktur Folder
```
program_coba5/
├── main.py                      # Entry point aplikasi Streamlit
├── analysis.R                   # Script R untuk analisis statistik
├── components/
│   ├── dashboard_ui.py          # UI Dashboard utama (monitoring)
│   └── style.py                 # CSS styling custom
├── modules/
│   ├── analysis.py              # Modul input & eksekusi analisis
│   └── history.py               # Modul tampilan riwayat database
├── services/
│   └── mqtt_service.py          # Service MQTT untuk data real-time
├── utils/
│   ├── database.py              # Database connection & queries
│   └── monte_carlo.py           # Monte Carlo simulation engine
├── assets/logo/                 # Logo perusahaan
├── plots/                       # Output plot dari R (generated)
├── temp_data/                   # Temporary Excel files
├── database_schema.sql          # Schema database awal
├── update_schema.sql            # Update schema v1
├── update_schema_v2.sql         # Update schema v2
├── RunningHours.xlsx            # Data historis jam operasi (4 line)
└── kerusakanTruckloader.xlsx    # Contoh data kerusakan
```

### Aliran Data
```
[FASE ANALISIS - Offline]
Excel Upload → Python (analysis.py) → R Script (analysis.R) → Parse Output → MySQL

[FASE PREDIKSI - Real-time]
MQTT Broker → mqtt_service.py → Database Update → Monte Carlo → Dashboard Alert
```

---

## DATABASE SCHEMA

### Database: `predictiveMaintenance`

#### Tabel 1: `reliability_analysis`
Menyimpan hasil analisis keandalan per mesin.

| Kolom | Tipe | Deskripsi |
|-------|------|-----------|
| id | INT PK | Auto increment |
| created_at | TIMESTAMP | Waktu analisis |
| machine_name | VARCHAR(255) | Nama mesin (e.g., "Truckloader-01") |
| line | VARCHAR(50) | Line produksi ("Line A/B/C/D") |
| area | VARCHAR(100) | Lokasi mesin |
| best_distribution | VARCHAR(50) | Distribusi terbaik: weibull/normal/lognormal/exponential |
| weibull_beta | FLOAT | Shape parameter (β) |
| weibull_eta | FLOAT | Scale parameter (η) |
| normal_mean, normal_sd | FLOAT | Parameter distribusi normal |
| lognormal_meanlog, lognormal_sdlog | FLOAT | Parameter distribusi lognormal |
| exponential_rate | FLOAT | Parameter distribusi exponential |
| mtbf_hours | FLOAT | Mean Time Between Failures |
| mttr_hours | FLOAT | Mean Time To Repair (default 0) |
| mttf_hours | FLOAT | Mean Time To Failure (MTBF - MTTR) |
| failure_threshold_hours | FLOAT | Waktu kritis saat R(t) = 30% |
| current_running_hours | FLOAT | Jam operasi saat analisis |
| remaining_life_hours | FLOAT | Sisa umur (RUL) |
| last_failure_date | DATETIME | Tanggal kerusakan terakhir |
| status | VARCHAR(50) | "Active" atau "Archived" |

#### Tabel 2: `daily_running_hours`
Melacak jam operasi harian per line (dari MQTT).

| Kolom | Tipe | Deskripsi |
|-------|------|-----------|
| id | INT PK | Auto increment |
| line | VARCHAR(50) | Line produksi |
| date | DATE | Tanggal |
| running_minutes | FLOAT | Total menit operasi |
| running_hours | FLOAT | Total jam (minutes/60) |
| total_production | INT | Jumlah produksi |
| UNIQUE KEY | (line, date) | Satu record per line per hari |

#### Tabel 3: `shift_running_hours`
Detail jam operasi per shift (3 shift/hari).

| Kolom | Tipe | Deskripsi |
|-------|------|-----------|
| id | INT PK | Auto increment |
| line | VARCHAR(50) | Line produksi |
| date | DATE | Tanggal |
| shift | INT | 1=23:00-07:00, 2=07:00-15:00, 3=15:00-23:00 |
| running_minutes | FLOAT | Menit operasi shift |
| running_hours | FLOAT | Jam operasi shift |
| UNIQUE KEY | (line, date, shift) | Satu record per shift |

---

## KONFIGURASI

### Database (utils/database.py)
```python
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "predictiveMaintenance",
    "port": 3307
}
```

### MQTT (services/mqtt_service.py)
```python
MQTT_BROKER = "10.14.41.225"
MQTT_PORT = 1773
MQTT_TOPIC = "iot-pergudangan/RnD/MaintenanceScheduling/+"
MQTT_USERNAME = "admin"
MQTT_PASSWORD = "password@123"
```

### Weight Thresholds (MQTT)
- FULL: >= 45.0 kg
- EMPTY: <= 2.0 kg
- FILLING: 2.0 < weight < 45.0

### Alert Thresholds (Days Until Maintenance)
- 🟢 SAFE: > 30 hari
- 🟡 WARNING: 14-30 hari
- 🟠 ALERT: 7-14 hari
- 🔴 CRITICAL: < 7 hari

---

## KOMPONEN UTAMA

### 1. main.py - Entry Point
- Konfigurasi halaman Streamlit
- Navigasi sidebar: Dashboard, Input Analisis, Riwayat
- Session state management
- Auto-refresh setiap 3 detik

### 2. analysis.R - Statistical Analysis Engine
**Input**: Excel file dengan kolom "TGL. MULAI" (tanggal kerusakan) dan opsional "TGL. SELESAI"

**Proses**:
1. Hitung TBF (Time Between Failures) menggunakan Monte Carlo untuk konversi ke running hours
2. Split data 80% training, 20% testing
3. Fit 4 distribusi: Normal, Lognormal, Weibull, Exponential
4. Seleksi model via Anderson-Darling test (p > 0.05, lowest AD)
5. Hitung MTBF, MTTR, MTTF
6. Hitung Critical Time (titik dimana R(t) = 30%)
7. Hitung accuracy metrics: MAPE, Coverage Probability, RMSE, MRE
8. Generate 5 plot: PDF, CDF, Reliability, Hazard, QQ

**Output ke STDOUT**:
```
DISTRIBUTION|weibull
MTBF|1234.56
MTTR|2.5
MTTF|1232.06
CRITICAL_TIME_30|987.65
WEIBULL_BETA|1.5
WEIBULL_ETA|1500.0
CURRENT_RUNNING_HOURS|500.0
CURRENT_RELIABILITY|0.85
LAST_FAILURE_DATE|2024-01-15 08:30:00
=== AD_TABLE_START ===
Weibull|0.45|0.12
Normal|1.23|0.03
...
=== AD_TABLE_END ===
```

### 3. monte_carlo.py - Prediction Engine
**Strategi Data**:
- Fase Analisis: Hanya Excel (RunningHours.xlsx)
- Fase Prediksi: Hanya Database (daily_running_hours)

**Fungsi Utama**:
- `run_monte_carlo_prediction_from_db()`: 1000 simulasi untuk prediksi hari hingga maintenance
- `get_maintenance_schedule_monte_carlo()`: Generate jadwal lengkap dengan alert level

### 4. dashboard_ui.py - Main Dashboard
**Komponen**:
- Header dengan logo perusahaan
- Status koneksi MQTT
- 4 KPI cards (Line A-D dengan weight & status)
- 3 Tab analisis:
  - Running Hours chart (Plotly line chart)
  - Reliability Curve dengan current position marker
  - Jadwal Perawatan (Monte Carlo prediction table)
- Sidebar forecast cards sorted by urgency

### 5. mqtt_service.py - Real-time Data
**Alur**:
1. Subscribe ke topic MQTT
2. Parse payload: "Line A:45.5"
3. Update WeigherState
4. Deteksi transisi EMPTY → FULL
5. Update database (+1 running minute)
6. Per-minute deduplication

---

## FORMULA MATEMATIKA

### Reliability Function R(t)
```
Weibull:     R(t) = exp(-(t/η)^β)
Exponential: R(t) = exp(-λt)
Normal:      R(t) = 1 - Φ((t-μ)/σ)
Lognormal:   R(t) = 1 - Φ((ln(t)-μ)/σ)
```

### Critical Time (R = 30%)
```
Weibull:     t_crit = η × (-ln(0.30))^(1/β)
Exponential: t_crit = -ln(0.30) / λ
Normal:      t_crit = μ + σ × Φ⁻¹(0.70)
Lognormal:   t_crit = exp(μ + σ × Φ⁻¹(0.70))
```

### MTBF (Mean Time Between Failures)
```
Weibull:     MTBF = η × Γ(1 + 1/β)
Exponential: MTBF = 1/λ
Normal:      MTBF = μ
Lognormal:   MTBF = exp(μ + σ²/2)
```

### Monte Carlo Prediction
```python
for i in range(1000):
    accumulated = 0
    days = 0
    while accumulated < remaining_hours:
        daily_hours = random.choice(daily_hours_pool)
        accumulated += daily_hours
        days += 1
    results.append(days)
predicted_days = median(results)
```

---

## CATATAN PENTING

### TBF vs TTF
Sistem ini menghitung **TBF (Time Between Failures)**, bukan TTF:
- TBF = waktu antar kerusakan berturut-turut (untuk repairable system)
- TTF = waktu dari mulai operasi hingga kegagalan pertama (untuk non-repairable system)
- Mesin produksi adalah repairable system, sehingga TBF yang tepat digunakan

### Data Separation
- **Analisis**: Menggunakan Excel saja (historical data)
- **Prediksi**: Menggunakan Database saja (real-time data)
- Ini mencegah double-counting dan menjaga konsistensi data

### Shift Schedule
- Shift 1: 23:00-07:00 (Malam) - tanggal mengikuti akhir shift
- Shift 2: 07:00-15:00 (Pagi)
- Shift 3: 15:00-23:00 (Siang)

### R Dependencies
```r
library(fitdistrplus)  # Distribution fitting
library(goftest)       # Goodness-of-fit testing
library(readxl)        # Excel reading
```

### Python Dependencies
```
streamlit
pandas
numpy
plotly
mysql-connector-python
paho-mqtt
openpyxl
scipy
```
```

---

## 📋 CONTOH PENGGUNAAN PROMPT

### Untuk Debugging
```
[Paste PROJECT_CONTEXT_PROMPT di atas]

Saya mengalami error berikut pada fungsi get_maintenance_schedule_monte_carlo():
[paste error message]

Tolong bantu saya debug masalah ini.
```

### Untuk Menambah Fitur
```
[Paste PROJECT_CONTEXT_PROMPT di atas]

Saya ingin menambahkan fitur export jadwal maintenance ke PDF.
Tolong buatkan implementasinya yang terintegrasi dengan sistem existing.
```

### Untuk Code Review
```
[Paste PROJECT_CONTEXT_PROMPT di atas]

Tolong review kode berikut dan berikan saran improvement:
[paste code]
```

### Untuk Dokumentasi
```
[Paste PROJECT_CONTEXT_PROMPT di atas]

Buatkan dokumentasi API untuk semua fungsi di utils/database.py
```

---

## 🔧 QUICK REFERENCE

### Menjalankan Aplikasi
```bash
cd /Users/ayyub/Documents/Project/predictive/program_coba5
streamlit run main.py
```

### Menjalankan R Script Manual
```bash
Rscript analysis.R temp_data/temp.xlsx RunningHours.xlsx
```

### Database Connection Test
```python
from utils.database import get_connection
conn = get_connection()
print("Connected!" if conn else "Failed!")
```

### File Penting untuk Modifikasi
| Tujuan | File |
|--------|------|
| Ubah UI Dashboard | components/dashboard_ui.py |
| Ubah logika analisis | analysis.R |
| Ubah prediksi Monte Carlo | utils/monte_carlo.py |
| Ubah koneksi database | utils/database.py |
| Ubah threshold MQTT | services/mqtt_service.py |
| Ubah navigasi/halaman | main.py |
