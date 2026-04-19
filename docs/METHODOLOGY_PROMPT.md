# Prompt Metodologi - Analisis Keandalan Mesin

> Prompt ini menjelaskan alur metodologi penelitian untuk analisis keandalan (reliability analysis) mesin produksi menggunakan pendekatan statistik dan simulasi Monte Carlo.

---

## 📋 CONTEXT PROMPT METODOLOGI

```
## KONTEKS PENELITIAN

Penelitian ini berfokus pada **Analisis Keandalan (Reliability Analysis)** mesin produksi di industri manufaktur menggunakan pendekatan statistik distribusi probabilitas dan simulasi Monte Carlo. Tujuan utama adalah menentukan karakteristik keandalan mesin untuk mendukung pengambilan keputusan perawatan preventif.

**Catatan Penting**: Ini adalah analisis keandalan (reliability analysis), BUKAN prediksi Remaining Useful Life (RUL). Perbedaannya:
- **Reliability Analysis**: Menganalisis probabilitas mesin tetap beroperasi pada waktu tertentu, menghasilkan kurva keandalan R(t) dan metrik MTBF/MTTF
- **RUL Prediction**: Memprediksi sisa waktu spesifik hingga kegagalan berdasarkan kondisi saat ini (biasanya menggunakan machine learning)

---

## ALUR METODOLOGI PENELITIAN

### TAHAP 1: PENGUMPULAN DATA
```
┌─────────────────────────────────────────────────────────────┐
│                    PENGUMPULAN DATA                         │
├─────────────────────────────────────────────────────────────┤
│  Input:                                                     │
│  • Data historis kerusakan mesin (failure history)          │
│    - Tanggal/waktu mulai kerusakan (TGL. MULAI)            │
│    - Tanggal/waktu selesai perbaikan (TGL. SELESAI)        │
│  • Data jam operasi harian (running hours)                  │
│    - Jam operasi per hari per line produksi                │
│    - Periode: minimal 30 hari data historis                │
│                                                             │
│  Sumber Data:                                               │
│  • Logbook maintenance                                      │
│  • Sistem SCADA/IoT                                         │
│  • Catatan operator                                         │
│                                                             │
│  Kriteria Data:                                             │
│  • Minimal 5 kejadian kerusakan (n ≥ 5)                    │
│  • Data kronologis (berurutan waktu)                       │
│  • Satu mesin/komponen yang sama                           │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 2: PERHITUNGAN TIME BETWEEN FAILURES (TBF)
```
┌─────────────────────────────────────────────────────────────┐
│              PERHITUNGAN TBF (Running Hours)                │
├─────────────────────────────────────────────────────────────┤
│  Konsep:                                                    │
│  TBF = Waktu operasi (running hours) antara dua kerusakan  │
│        berturut-turut pada sistem yang dapat diperbaiki     │
│        (repairable system)                                  │
│                                                             │
│  Mengapa TBF bukan TTF?                                     │
│  • TTF (Time To Failure): untuk sistem tidak dapat          │
│    diperbaiki (non-repairable), sekali rusak dibuang       │
│  • TBF (Time Between Failures): untuk sistem dapat          │
│    diperbaiki, setelah rusak diperbaiki lalu beroperasi    │
│    kembali → mesin produksi termasuk kategori ini          │
│                                                             │
│  Metode Konversi ke Running Hours:                          │
│  Karena data kerusakan dalam jam kalender, perlu konversi  │
│  ke jam operasi aktual menggunakan simulasi Monte Carlo:    │
│                                                             │
│  Untuk setiap interval antar kerusakan:                     │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ IF data running hours tersedia untuk periode tsb:    │  │
│  │    TBF = Σ(daily_running_hours) dalam periode        │  │
│  │ ELSE:                                                │  │
│  │    Simulasi Monte Carlo (n=500):                     │  │
│  │    - Sampling dari pool data running hours historis  │  │
│  │    - TBF = median dari hasil simulasi                │  │
│  │ END IF                                               │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  Output: Vektor TBF = [tbf₁, tbf₂, tbf₃, ..., tbfₙ₋₁]     │
│          dimana n = jumlah kerusakan                        │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 3: PERHITUNGAN MTTR (Mean Time To Repair)
```
┌─────────────────────────────────────────────────────────────┐
│                    PERHITUNGAN MTTR                         │
├─────────────────────────────────────────────────────────────┤
│  Formula:                                                   │
│                                                             │
│  Repair_Time(i) = TGL_SELESAI(i) - TGL_MULAI(i)            │
│                                                             │
│  MTTR = (1/n) × Σ Repair_Time(i)                           │
│                                                             │
│  Keterangan:                                                │
│  • MTTR dalam satuan jam (hours)                           │
│  • Jika data TGL_SELESAI tidak tersedia, MTTR = 0          │
│  • MTTR menggambarkan rata-rata waktu perbaikan            │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 4: PEMBAGIAN DATA (TRAIN-TEST SPLIT)
```
┌─────────────────────────────────────────────────────────────┐
│                   PEMBAGIAN DATA                            │
├─────────────────────────────────────────────────────────────┤
│  Tujuan: Validasi model dengan data yang tidak digunakan   │
│          dalam proses fitting                               │
│                                                             │
│  Metode: Hold-out validation                                │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Data TBF (n sampel)                                │   │
│  │  ┌────────────────────────┬────────────────────┐   │   │
│  │  │   Training Data (80%)  │  Test Data (20%)   │   │   │
│  │  │   n_train = ⌊0.8×n⌋    │  n_test = n-n_train│   │   │
│  │  └────────────────────────┴────────────────────┘   │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Penggunaan:                                                │
│  • Training: Fitting distribusi probabilitas               │
│  • Testing: Validasi dan perhitungan metrik akurasi        │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 5: FITTING DISTRIBUSI PROBABILITAS
```
┌─────────────────────────────────────────────────────────────┐
│              FITTING DISTRIBUSI PROBABILITAS                │
├─────────────────────────────────────────────────────────────┤
│  Distribusi yang Diuji (4 distribusi):                      │
│                                                             │
│  1. DISTRIBUSI WEIBULL                                      │
│     f(t) = (β/η) × (t/η)^(β-1) × exp(-(t/η)^β)             │
│     Parameter: β (shape), η (scale)                         │
│     Karakteristik:                                          │
│     • β < 1: Failure rate menurun (infant mortality)       │
│     • β = 1: Failure rate konstan (= Exponential)          │
│     • β > 1: Failure rate meningkat (wear-out)             │
│                                                             │
│  2. DISTRIBUSI EXPONENTIAL                                  │
│     f(t) = λ × exp(-λt)                                    │
│     Parameter: λ (rate)                                     │
│     Karakteristik: Failure rate konstan (memoryless)       │
│                                                             │
│  3. DISTRIBUSI NORMAL                                       │
│     f(t) = (1/(σ√2π)) × exp(-((t-μ)²)/(2σ²))              │
│     Parameter: μ (mean), σ (std deviation)                 │
│     Karakteristik: Simetris, untuk wear-out failure        │
│                                                             │
│  4. DISTRIBUSI LOGNORMAL                                    │
│     f(t) = (1/(tσ√2π)) × exp(-((ln(t)-μ)²)/(2σ²))         │
│     Parameter: μ (meanlog), σ (sdlog)                      │
│     Karakteristik: Right-skewed, untuk repair time         │
│                                                             │
│  Metode Fitting: Maximum Likelihood Estimation (MLE)        │
│  Library: fitdistrplus (R)                                  │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 6: UJI KECOCOKAN (GOODNESS-OF-FIT TEST)
```
┌─────────────────────────────────────────────────────────────┐
│                UJI ANDERSON-DARLING (AD)                    │
├─────────────────────────────────────────────────────────────┤
│  Tujuan: Menguji apakah data mengikuti distribusi tertentu │
│                                                             │
│  Formula Anderson-Darling:                                  │
│                                                             │
│  A² = -n - (1/n) × Σ[(2i-1) × (ln(F(Yᵢ)) + ln(1-F(Yₙ₊₁₋ᵢ)))]│
│                                                             │
│  dimana:                                                    │
│  • n = jumlah sampel                                       │
│  • Yᵢ = data terurut                                       │
│  • F = CDF distribusi yang diuji                           │
│                                                             │
│  Hipotesis:                                                 │
│  • H₀: Data mengikuti distribusi yang diuji               │
│  • H₁: Data tidak mengikuti distribusi yang diuji         │
│                                                             │
│  Kriteria Keputusan:                                        │
│  • p-value > 0.05 → Gagal tolak H₀ (distribusi cocok)     │
│  • p-value ≤ 0.05 → Tolak H₀ (distribusi tidak cocok)     │
│                                                             │
│  Pemilihan Distribusi Terbaik:                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 1. Filter distribusi dengan p-value > 0.05           │  │
│  │ 2. Dari yang lolos, pilih dengan AD statistic        │  │
│  │    terendah (paling fit dengan data)                 │  │
│  │ 3. Jika tidak ada yang p > 0.05, pilih AD terendah   │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 7: PERHITUNGAN METRIK KEANDALAN
```
┌─────────────────────────────────────────────────────────────┐
│               METRIK KEANDALAN UTAMA                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. MTBF (Mean Time Between Failures)                       │
│  ───────────────────────────────────                        │
│  Rata-rata waktu operasi antar kerusakan                   │
│                                                             │
│  Formula per distribusi:                                    │
│  • Weibull:     MTBF = η × Γ(1 + 1/β)                      │
│  • Exponential: MTBF = 1/λ                                 │
│  • Normal:      MTBF = μ                                   │
│  • Lognormal:   MTBF = exp(μ + σ²/2)                       │
│                                                             │
│  2. MTTF (Mean Time To Failure)                            │
│  ──────────────────────────────                             │
│  Waktu operasi efektif (tidak termasuk waktu perbaikan)    │
│                                                             │
│  MTTF = MTBF - MTTR                                        │
│                                                             │
│  3. FUNGSI KEANDALAN R(t)                                  │
│  ────────────────────────                                   │
│  Probabilitas mesin tetap beroperasi hingga waktu t        │
│                                                             │
│  • Weibull:     R(t) = exp(-(t/η)^β)                       │
│  • Exponential: R(t) = exp(-λt)                            │
│  • Normal:      R(t) = 1 - Φ((t-μ)/σ)                      │
│  • Lognormal:   R(t) = 1 - Φ((ln(t)-μ)/σ)                  │
│                                                             │
│  4. WAKTU KRITIS (Critical Time @ R = 30%)                 │
│  ─────────────────────────────────────────                  │
│  Waktu dimana keandalan menurun hingga 30%                 │
│  (70% probabilitas sudah mengalami kegagalan)              │
│                                                             │
│  t_critical = F⁻¹(0.70)  dimana F = CDF distribusi        │
│                                                             │
│  • Weibull:     t_crit = η × (-ln(0.30))^(1/β)            │
│  • Exponential: t_crit = -ln(0.30) / λ                    │
│  • Normal:      t_crit = μ + σ × Φ⁻¹(0.70)                │
│  • Lognormal:   t_crit = exp(μ + σ × Φ⁻¹(0.70))           │
│                                                             │
│  5. FUNGSI LAJU KEGAGALAN h(t) - Hazard Rate              │
│  ───────────────────────────────────────────                │
│  Laju kegagalan sesaat pada waktu t                        │
│                                                             │
│  h(t) = f(t) / R(t)                                        │
│                                                             │
│  • Weibull:     h(t) = (β/η) × (t/η)^(β-1)                │
│  • Exponential: h(t) = λ (konstan)                        │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 8: VALIDASI MODEL (METRIK AKURASI)
```
┌─────────────────────────────────────────────────────────────┐
│                  METRIK AKURASI MODEL                       │
├─────────────────────────────────────────────────────────────┤
│  Dihitung pada data testing (20%)                          │
│                                                             │
│  1. MAPE (Mean Absolute Percentage Error)                  │
│  ────────────────────────────────────────                   │
│  Mengukur rata-rata persentase kesalahan absolut           │
│                                                             │
│  MAPE = (Σ|actual - predicted| / Σ actual) × 100%          │
│                                                             │
│  Interpretasi:                                              │
│  • < 10%: Sangat baik                                      │
│  • 10-20%: Baik                                            │
│  • 20-50%: Cukup                                           │
│  • > 50%: Kurang baik                                      │
│                                                             │
│  2. Coverage Probability                                    │
│  ───────────────────────                                    │
│  Persentase data aktual yang berada dalam interval         │
│  kepercayaan 95% dari distribusi                           │
│                                                             │
│  Coverage = (jumlah data dalam CI 95% / total) × 100%      │
│                                                             │
│  CI 95% = [Q(0.025), Q(0.975)]                             │
│                                                             │
│  3. RMSE (Root Mean Square Error)                          │
│  ────────────────────────────────                           │
│  Akar rata-rata kuadrat kesalahan                          │
│                                                             │
│  RMSE = √(Σ(actual - predicted)² / n)                      │
│                                                             │
│  4. MRE (Mean Relative Error)                              │
│  ────────────────────────────                               │
│  Rata-rata kesalahan relatif                               │
│                                                             │
│  MRE = (1/n) × Σ(|actual - predicted| / actual)            │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 9: VISUALISASI HASIL
```
┌─────────────────────────────────────────────────────────────┐
│                    VISUALISASI OUTPUT                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. PLOT PDF (Probability Density Function)                │
│     Menampilkan histogram data TBF dengan overlay          │
│     kurva PDF dari keempat distribusi                      │
│                                                             │
│  2. PLOT CDF (Cumulative Distribution Function)            │
│     Perbandingan ECDF data dengan CDF teoritis             │
│                                                             │
│  3. PLOT RELIABILITY R(t)                                  │
│     Kurva keandalan terhadap waktu operasi                 │
│     Menunjukkan probabilitas survival pada setiap t        │
│                                                             │
│  4. PLOT HAZARD RATE h(t)                                  │
│     Kurva laju kegagalan terhadap waktu                    │
│     Menunjukkan karakteristik failure pattern              │
│                                                             │
│  5. Q-Q PLOT (Quantile-Quantile Plot)                      │
│     Validasi visual kecocokan distribusi                   │
│     Data mendekati garis diagonal = fit baik               │
└─────────────────────────────────────────────────────────────┘
```

### TAHAP 10: PENENTUAN JADWAL PERAWATAN
```
┌─────────────────────────────────────────────────────────────┐
│              PENENTUAN JADWAL PERAWATAN                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Berbasis Waktu Kritis (R = 30%):                          │
│  ──────────────────────────────────                         │
│  Perawatan preventif dijadwalkan SEBELUM waktu kritis      │
│  untuk mencegah kegagalan tak terduga                      │
│                                                             │
│  Simulasi Monte Carlo untuk Estimasi Waktu:                │
│  ──────────────────────────────────────────                 │
│  Karena jam operasi per hari bervariasi, digunakan         │
│  Monte Carlo untuk memprediksi HARI hingga maintenance     │
│                                                             │
│  Algoritma (n_sim = 1000):                                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ remaining_hours = t_critical - current_running_hours │  │
│  │                                                      │  │
│  │ FOR i = 1 TO 1000:                                   │  │
│  │     accumulated = 0                                  │  │
│  │     days = 0                                         │  │
│  │     WHILE accumulated < remaining_hours:             │  │
│  │         daily_hours = random_sample(historical_data) │  │
│  │         accumulated += daily_hours                   │  │
│  │         days += 1                                    │  │
│  │     END WHILE                                        │  │
│  │     results[i] = days                                │  │
│  │ END FOR                                              │  │
│  │                                                      │  │
│  │ predicted_days = median(results)                     │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  Sistem Alert Berdasarkan Sisa Waktu:                      │
│  • CRITICAL (Merah): < 7 hari                              │
│  • ALERT (Oranye): 7-14 hari                               │
│  • WARNING (Kuning): 14-30 hari                            │
│  • SAFE (Hijau): > 30 hari                                 │
└─────────────────────────────────────────────────────────────┘
```

---

## DIAGRAM ALUR METODOLOGI

```
┌─────────────┐
│ START       │
└──────┬──────┘
       ▼
┌──────────────────────────────────────┐
│ 1. PENGUMPULAN DATA                  │
│    • Data kerusakan (failure dates)  │
│    • Data jam operasi (running hours)│
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 2. PERHITUNGAN TBF                   │
│    • Konversi ke running hours       │
│    • Monte Carlo untuk gap data      │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 3. PERHITUNGAN MTTR                  │
│    • Rata-rata waktu perbaikan       │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 4. PEMBAGIAN DATA                    │
│    • 80% Training, 20% Testing       │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 5. FITTING DISTRIBUSI                │
│    • Weibull, Exponential            │
│    • Normal, Lognormal               │
│    • Metode: MLE                     │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 6. UJI ANDERSON-DARLING              │
│    • Hitung AD statistic & p-value   │
│    • Pilih distribusi terbaik        │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 7. HITUNG METRIK KEANDALAN           │
│    • MTBF, MTTF                      │
│    • R(t), h(t)                      │
│    • Waktu Kritis (R=30%)            │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 8. VALIDASI MODEL                    │
│    • MAPE, Coverage Probability      │
│    • RMSE, MRE                       │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 9. VISUALISASI                       │
│    • PDF, CDF, Reliability           │
│    • Hazard Rate, Q-Q Plot           │
└──────────────────┬───────────────────┘
                   ▼
┌──────────────────────────────────────┐
│ 10. JADWAL PERAWATAN                 │
│     • Monte Carlo prediction         │
│     • Alert system                   │
└──────────────────┬───────────────────┘
                   ▼
┌─────────────┐
│ END         │
└─────────────┘
```

---

## REFERENSI TEORI

### Reliability Engineering
- Keandalan (Reliability): Probabilitas suatu sistem beroperasi tanpa kegagalan selama periode waktu tertentu dalam kondisi operasi yang ditentukan
- R(t) = P(T > t) dimana T adalah random variable waktu kegagalan

### Distribusi Weibull dalam Reliability
Distribusi Weibull paling umum digunakan karena fleksibilitasnya:
- β < 1: Early failure (burn-in period)
- β = 1: Random failure (useful life)
- β > 1: Wear-out failure (aging)

### Bathtub Curve
Kurva laju kegagalan tipikal memiliki 3 fase:
1. Infant Mortality (decreasing failure rate)
2. Useful Life (constant failure rate)
3. Wear-out (increasing failure rate)
```

---

## Cara Penggunaan untuk Proposal

Prompt ini dapat digunakan untuk:

1. **Bab Metodologi** - Jelaskan setiap tahap secara detail
2. **Landasan Teori** - Gunakan formula dan definisi
3. **Desain Sistem** - Gunakan diagram alur
4. **Diskusi** - Gunakan interpretasi metrik akurasi
