# Flowchart Metodologi - Analisis Keandalan Mesin

## Flowchart untuk Mermaid Editor

```mermaid
flowchart TB
    subgraph PHASE1["📥 FASE 1: PENGUMPULAN DATA"]
        START([MULAI]) --> INPUT1[/Input: Data Historis<br/>Kerusakan Mesin/]
        INPUT1 --> INPUT2[/Input: Data Jam Operasi<br/>Harian Running Hours/]
        INPUT2 --> VALIDATE{Data Valid?<br/>n ≥ 5 kejadian}
        VALIDATE -->|Tidak| COLLECT[Kumpulkan<br/>Data Tambahan]
        COLLECT --> INPUT1
    end

    subgraph PHASE2["⏱️ FASE 2: PERHITUNGAN TBF"]
        VALIDATE -->|Ya| SORT[Urutkan Data<br/>Berdasarkan Waktu]
        SORT --> CALC_GAP[Hitung Selisih Waktu<br/>Antar Kerusakan]
        CALC_GAP --> CHECK_RH{Data Running<br/>Hours Tersedia?}
        CHECK_RH -->|Ya| SUM_RH[TBF = Σ Daily<br/>Running Hours]
        CHECK_RH -->|Tidak| MC_TBF[Monte Carlo<br/>Sampling n=500]
        SUM_RH --> TBF_VECTOR{{Vektor TBF<br/>dalam Running Hours}}
        MC_TBF --> TBF_VECTOR
    end

    subgraph PHASE3["🔧 FASE 3: MTTR"]
        TBF_VECTOR --> CHECK_END{Data Waktu<br/>Selesai Ada?}
        CHECK_END -->|Ya| CALC_MTTR[MTTR = Mean<br/>Repair Time]
        CHECK_END -->|Tidak| MTTR_ZERO{{MTTR = 0}}
        CALC_MTTR --> SPLIT
        MTTR_ZERO --> SPLIT
    end

    subgraph PHASE4["📊 FASE 4: SPLIT DATA"]
        SPLIT[Split Data<br/>80% Train, 20% Test]
        SPLIT --> TRAIN{{Data Training}}
        SPLIT --> TEST{{Data Testing}}
    end

    subgraph PHASE5["📈 FASE 5: FITTING DISTRIBUSI"]
        TRAIN --> FIT_W[Fit Distribusi<br/>WEIBULL]
        TRAIN --> FIT_E[Fit Distribusi<br/>EXPONENTIAL]
        TRAIN --> FIT_N[Fit Distribusi<br/>NORMAL]
        TRAIN --> FIT_LN[Fit Distribusi<br/>LOGNORMAL]

        FIT_W --> MLE1[MLE: β, η]
        FIT_E --> MLE2[MLE: λ]
        FIT_N --> MLE3[MLE: μ, σ]
        FIT_LN --> MLE4[MLE: μlog, σlog]
    end

    subgraph PHASE6["🧪 FASE 6: UJI KECOCOKAN"]
        MLE1 & MLE2 & MLE3 & MLE4 --> AD_TEST[Uji Anderson-Darling<br/>untuk setiap distribusi]
        AD_TEST --> CALC_P[Hitung AD Statistic<br/>& P-Value]
        CALC_P --> SELECT{P-Value > 0.05?}
        SELECT -->|Ya, Multiple| LOWEST_AD[Pilih AD<br/>Terendah]
        SELECT -->|Ya, Single| BEST_DIST
        SELECT -->|Tidak Ada| LOWEST_AD
        LOWEST_AD --> BEST_DIST{{Distribusi Terbaik<br/>Terpilih}}
    end

    subgraph PHASE7["📋 FASE 7: METRIK KEANDALAN"]
        BEST_DIST --> CALC_MTBF[Hitung MTBF<br/>dari Distribusi]
        CALC_MTBF --> CALC_MTTF[MTTF = MTBF - MTTR]
        CALC_MTTF --> CALC_RT[Hitung Fungsi<br/>Keandalan R t]
        CALC_RT --> CALC_CRIT[Hitung Waktu Kritis<br/>t saat R = 30%]
        CALC_CRIT --> CALC_HT[Hitung Hazard<br/>Rate h t]
    end

    subgraph PHASE8["✅ FASE 8: VALIDASI"]
        TEST --> VAL_MAPE[Hitung MAPE]
        TEST --> VAL_COV[Hitung Coverage<br/>Probability]
        TEST --> VAL_RMSE[Hitung RMSE]
        TEST --> VAL_MRE[Hitung MRE]
        CALC_HT --> METRICS{{Metrik Keandalan<br/>Lengkap}}
        VAL_MAPE & VAL_COV & VAL_RMSE & VAL_MRE --> ACCURACY{{Metrik Akurasi<br/>Model}}
    end

    subgraph PHASE9["📊 FASE 9: VISUALISASI"]
        METRICS --> PLOT_PDF[/Generate Plot PDF/]
        METRICS --> PLOT_CDF[/Generate Plot CDF/]
        METRICS --> PLOT_REL[/Generate Plot<br/>Reliability R t/]
        METRICS --> PLOT_HAZ[/Generate Plot<br/>Hazard h t/]
        ACCURACY --> PLOT_QQ[/Generate Q-Q Plot/]
    end

    subgraph PHASE10["🗓️ FASE 10: JADWAL PERAWATAN"]
        METRICS --> GET_CURR[Hitung Jam Operasi<br/>Saat Ini]
        GET_CURR --> CALC_REM[Remaining Hours =<br/>t_critical - current]
        CALC_REM --> MC_PRED[Monte Carlo Prediksi<br/>n=1000 simulasi]
        MC_PRED --> PRED_DAYS[Prediksi Hari<br/>= Median Hasil]
        PRED_DAYS --> ALERT{Sisa Hari?}
        ALERT -->|"> 30"| SAFE[/🟢 SAFE/]
        ALERT -->|"14-30"| WARNING[/🟡 WARNING/]
        ALERT -->|"7-14"| ALERT_ST[/🟠 ALERT/]
        ALERT -->|"< 7"| CRITICAL[/🔴 CRITICAL/]
    end

    PLOT_PDF & PLOT_CDF & PLOT_REL & PLOT_HAZ & PLOT_QQ --> REPORT
    SAFE & WARNING & ALERT_ST & CRITICAL --> REPORT[/Output: Laporan<br/>Analisis Keandalan/]
    REPORT --> END([SELESAI])

    style START fill:#4CAF50,color:#fff
    style END fill:#4CAF50,color:#fff
    style BEST_DIST fill:#2196F3,color:#fff
    style METRICS fill:#9C27B0,color:#fff
    style ACCURACY fill:#FF9800,color:#fff
```

---

## Flowchart Sederhana (untuk Proposal)

```mermaid
flowchart LR
    subgraph INPUT["INPUT"]
        A[Data Kerusakan] --> B[Data Running Hours]
    end

    subgraph PROCESS["PROSES"]
        B --> C[Hitung TBF]
        C --> D[Fit 4 Distribusi]
        D --> E[Uji Anderson-Darling]
        E --> F[Pilih Distribusi Terbaik]
        F --> G[Hitung Metrik Keandalan]
    end

    subgraph OUTPUT["OUTPUT"]
        G --> H[MTBF, MTTF]
        G --> I[Kurva R t]
        G --> J[Waktu Kritis]
        G --> K[Jadwal Perawatan]
    end

    style INPUT fill:#E3F2FD
    style PROCESS fill:#E8F5E9
    style OUTPUT fill:#FFF3E0
```

---

## Diagram Konseptual Reliability Analysis

```mermaid
graph TB
    subgraph CONCEPT["KONSEP ANALISIS KEANDALAN"]
        direction TB

        FAIL[("Kejadian<br/>Kerusakan")] --> TBF["TBF<br/>(Time Between Failures)"]
        TBF --> DIST["Distribusi<br/>Probabilitas"]

        DIST --> W["Weibull<br/>β, η"]
        DIST --> E["Exponential<br/>λ"]
        DIST --> N["Normal<br/>μ, σ"]
        DIST --> LN["Lognormal<br/>μlog, σlog"]

        W & E & N & LN --> BEST["Distribusi<br/>Terbaik"]

        BEST --> RT["R(t)<br/>Fungsi Keandalan"]
        BEST --> HT["h(t)<br/>Laju Kegagalan"]
        BEST --> MTBF["MTBF<br/>Mean Time Between Failures"]

        RT --> CRIT["Waktu Kritis<br/>R(t) = 30%"]
        CRIT --> MAINT["Jadwal<br/>Perawatan Preventif"]
    end

    style FAIL fill:#f44336,color:#fff
    style BEST fill:#2196F3,color:#fff
    style MAINT fill:#4CAF50,color:#fff
```

---

## Bathtub Curve (Kurva Laju Kegagalan)

```mermaid
xychart-beta
    title "Bathtub Curve - Hazard Rate h(t)"
    x-axis "Waktu Operasi (t)" [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    y-axis "Laju Kegagalan h(t)" 0 --> 5
    line "Hazard Rate" [4, 2.5, 1.5, 1, 1, 1, 1, 1.2, 1.8, 2.5, 4]
```

**Interpretasi Bathtub Curve:**
- **Fase 1 (Infant Mortality)**: h(t) menurun - kegagalan awal akibat cacat manufaktur
- **Fase 2 (Useful Life)**: h(t) konstan - kegagalan acak
- **Fase 3 (Wear-out)**: h(t) meningkat - kegagalan akibat keausan

---

## Formula Utama (untuk Referensi)

### Fungsi Keandalan R(t)

| Distribusi | Formula R(t) |
|------------|--------------|
| Weibull | $R(t) = e^{-(t/\eta)^\beta}$ |
| Exponential | $R(t) = e^{-\lambda t}$ |
| Normal | $R(t) = 1 - \Phi\left(\frac{t-\mu}{\sigma}\right)$ |
| Lognormal | $R(t) = 1 - \Phi\left(\frac{\ln(t)-\mu}{\sigma}\right)$ |

### MTBF per Distribusi

| Distribusi | Formula MTBF |
|------------|--------------|
| Weibull | $MTBF = \eta \cdot \Gamma(1 + 1/\beta)$ |
| Exponential | $MTBF = 1/\lambda$ |
| Normal | $MTBF = \mu$ |
| Lognormal | $MTBF = e^{\mu + \sigma^2/2}$ |

### Waktu Kritis (R = 30%)

| Distribusi | Formula t_critical |
|------------|-------------------|
| Weibull | $t_{crit} = \eta \cdot (-\ln(0.30))^{1/\beta}$ |
| Exponential | $t_{crit} = -\ln(0.30) / \lambda$ |
| Normal | $t_{crit} = \mu + \sigma \cdot \Phi^{-1}(0.70)$ |
| Lognormal | $t_{crit} = e^{\mu + \sigma \cdot \Phi^{-1}(0.70)}$ |
