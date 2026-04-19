# Context Prompt (Versi Ringkas)

> Copy-paste prompt di bawah ini untuk memberikan konteks project ke AI assistant.

---

```
## PROJECT CONTEXT: Production Reliability System

Kamu memahami sistem Predictive Maintenance berbasis Streamlit untuk monitoring keandalan mesin dan penjadwalan perawatan.

### TECH STACK
- Frontend: Streamlit (Python 3.13)
- Analysis: R (fitdistrplus, goftest)
- Database: MySQL (predictiveMaintenance, port 3307)
- IoT: MQTT (10.14.41.225:1773)

### STRUKTUR FILE
```
main.py                 → Entry point Streamlit
analysis.R              → Statistical analysis (TBF, distribusi, MTBF)
components/
  dashboard_ui.py       → UI Dashboard monitoring
  style.py              → CSS styling
modules/
  analysis.py           → Input & eksekusi analisis
  history.py            → Tampilan riwayat
services/
  mqtt_service.py       → MQTT real-time data
utils/
  database.py           → MySQL queries
  monte_carlo.py        → Prediksi Monte Carlo
```

### DATABASE TABLES
1. `reliability_analysis` - Hasil analisis per mesin (distribusi, MTBF, MTTR, threshold)
2. `daily_running_hours` - Jam operasi harian per line (dari MQTT)
3. `shift_running_hours` - Jam operasi per shift (3 shift/hari)

### ALUR SISTEM
1. **Analisis**: Upload Excel kerusakan → R script → Fit distribusi → Simpan ke DB
2. **Prediksi**: Ambil data DB → Monte Carlo 1000 simulasi → Prediksi hari maintenance
3. **Monitoring**: MQTT weight data → Deteksi cycle (EMPTY→FULL) → Update running hours

### FORMULA KUNCI
- TBF = Time Between Failures (bukan TTF)
- MTBF = Mean(TBF) berdasarkan distribusi terbaik
- MTTF = MTBF - MTTR
- Critical Time = Waktu saat R(t) = 30%
- Distribusi: Weibull, Normal, Lognormal, Exponential
- Seleksi: Anderson-Darling test (p > 0.05, lowest AD)

### ALERT LEVELS
- 🟢 SAFE: > 30 hari
- 🟡 WARNING: 14-30 hari
- 🟠 ALERT: 7-14 hari
- 🔴 CRITICAL: < 7 hari

### WEIGHT THRESHOLDS (MQTT)
- FULL: >= 45.0 kg
- EMPTY: <= 2.0 kg

### DATA SEPARATION
- Analisis: Hanya Excel (historical)
- Prediksi: Hanya Database (real-time)

### SHIFT SCHEDULE
- Shift 1: 23:00-07:00 (Malam)
- Shift 2: 07:00-15:00 (Pagi)
- Shift 3: 15:00-23:00 (Siang)
```

---

## Cara Pakai

1. Copy seluruh teks dalam blok ``` di atas
2. Paste di awal percakapan dengan AI assistant
3. Lanjutkan dengan pertanyaan/request Anda

Contoh:
```
[Paste context prompt]

Tolong jelaskan bagaimana fungsi get_db_running_hours_since() bekerja dan bagaimana ia menghitung gap hours.
```
