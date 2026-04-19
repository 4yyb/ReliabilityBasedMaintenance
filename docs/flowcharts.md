# Flowchart Program - Production Reliability System

## Legenda Simbol Flowchart

```
([  ])     = Terminal (Start/End)
[   ]      = Process (Proses)
[/  /]     = Input/Output (Parallelogram)
{   }      = Decision (Diamond)
[(  )]     = Database (Cylinder)
[[  ]]     = Subroutine/Predefined Process
{{  }}     = Preparation/Initialization
```

---

## 1. Main Application Flow (Alur Utama Aplikasi)

```mermaid
flowchart TB
    START([🚀 START]) --> INIT{{Initialize Streamlit<br/>Session State}}
    INIT --> CONFIG[/Page Config:<br/>title, layout, icon/]
    CONFIG --> LOAD_CSS[Load CSS Styling]
    LOAD_CSS --> SIDEBAR[/Display Sidebar<br/>Navigation Menu/]

    SIDEBAR --> SELECT{User Selects<br/>Page?}

    SELECT -->|"Dashboard"| DASH[[dashboard_ui.show]]
    SELECT -->|"Input Analisis"| ANALYSIS[[analysis.show]]
    SELECT -->|"Riwayat"| HISTORY[[history.show]]

    DASH --> REFRESH{Auto Refresh<br/>3 seconds}
    REFRESH -->|Yes| DASH

    ANALYSIS --> CLEANUP[Cleanup Session State]
    HISTORY --> CLEANUP
    CLEANUP --> SIDEBAR

    style START fill:#4CAF50,color:#fff
    style INIT fill:#FFF9C4
    style CONFIG fill:#E3F2FD
    style SIDEBAR fill:#E3F2FD
    style SELECT fill:#FFECB3
```

---

## 2. Analysis Process Flow (Alur Proses Analisis Lengkap)

```mermaid
flowchart TB
    START([START: Analysis Page]) --> INIT{{Initialize<br/>Session Variables}}

    subgraph INPUT_SECTION["📥 INPUT SECTION"]
        INIT --> SHOW_FORM[/Display Input Form/]
        SHOW_FORM --> INPUT_MACHINE[/Input: Machine Name/]
        SHOW_FORM --> INPUT_LINE[/Input: Production Line/]
        SHOW_FORM --> INPUT_AREA[/Input: Area Location/]
        SHOW_FORM --> INPUT_FILE[/Input: Upload Excel File<br/>Failure History/]
    end

    INPUT_MACHINE & INPUT_LINE & INPUT_AREA & INPUT_FILE --> VALIDATE{All Fields<br/>Filled?}
    VALIDATE -->|No| ERROR[/Display Error:<br/>"Complete all fields"/]
    ERROR --> SHOW_FORM

    VALIDATE -->|Yes| SAVE_TEMP[Save to<br/>temp_data/temp.xlsx]

    subgraph R_EXECUTION["⚙️ R SCRIPT EXECUTION"]
        SAVE_TEMP --> FIND_R[Find R Executable Path]
        FIND_R --> CHECK_R{R Found?}
        CHECK_R -->|No| R_ERROR[/Display Error:<br/>"R not installed"/]
        CHECK_R -->|Yes| EXEC_R[Execute: Rscript<br/>analysis.R temp.xlsx]
        EXEC_R --> SPINNER[/Display Spinner:<br/>"Menganalisis..."/]
    end

    subgraph R_INTERNAL["📊 R ANALYSIS PROCESS"]
        SPINNER --> R_READ[/R: Read Excel Data/]
        R_READ --> R_CHECK{Rows >= 5?}
        R_CHECK -->|No| R_FAIL[/Output: Error<br/>Insufficient data/]
        R_CHECK -->|Yes| R_CALC_TBF[Calculate TBF<br/>Time Between Failures]
        R_CALC_TBF --> R_MC[Monte Carlo Simulation<br/>for Running Hours]
        R_MC --> R_FIT[Fit 4 Distributions:<br/>Normal, Lognormal,<br/>Weibull, Exponential]
        R_FIT --> R_AD[Anderson-Darling Test]
        R_AD --> R_SELECT[Select Best Distribution<br/>lowest AD, p > 0.05]
        R_SELECT --> R_METRICS[Calculate Metrics:<br/>MTBF, MTTR, MTTF,<br/>Critical Time R=30%]
        R_METRICS --> R_ACCURACY[Calculate Accuracy:<br/>MAPE, Coverage,<br/>RMSE, MRE]
        R_ACCURACY --> R_PLOTS[Generate 5 Plots:<br/>PDF, CDF, Reliability,<br/>Hazard, QQ]
        R_PLOTS --> R_OUTPUT[/Output to STDOUT:<br/>DISTRIBUTION, MTBF,.../]
    end

    subgraph PARSE_DISPLAY["🔍 PARSE & DISPLAY"]
        R_OUTPUT --> PARSE[Parse R Output<br/>using Regex]
        R_FAIL --> PARSE_ERROR[/Display R Error/]
        PARSE --> EXTRACT{{Extract Values:<br/>Distribution, Parameters,<br/>Metrics, AD Table}}
        EXTRACT --> DISPLAY_METRICS[/Display Key Metrics:<br/>MTBF, MTTR, MTTF/]
        DISPLAY_METRICS --> DISPLAY_STATUS[/Display Current Status:<br/>Running Hours, Reliability%/]
        DISPLAY_STATUS --> DISPLAY_TABLE[/Display Distribution<br/>Comparison Table/]
        DISPLAY_TABLE --> DISPLAY_ACC[/Display Accuracy Metrics/]
        DISPLAY_ACC --> DISPLAY_PLOTS[/Display 5 Plots in Tabs/]
    end

    subgraph SAVE_DB["💾 SAVE TO DATABASE"]
        DISPLAY_PLOTS --> DUP_CHECK{Check Duplicate<br/>in Database?}
        DUP_CHECK -->|Yes| WARN[/Display Warning:<br/>"Data exists"/]
        DUP_CHECK -->|No| SHOW_SAVE[/Display Save Button/]
        WARN --> CONFIRM{User Confirms<br/>Overwrite?}
        CONFIRM -->|No| END1([END])
        CONFIRM -->|Yes| SHOW_SAVE
        SHOW_SAVE --> USER_SAVE{User Clicks<br/>Save?}
        USER_SAVE -->|No| END2([END])
        USER_SAVE -->|Yes| INSERT[(INSERT/UPDATE<br/>reliability_analysis)]
        INSERT --> SUCCESS[/Display Success Message/]
        SUCCESS --> END3([END])
    end

    R_ERROR --> END4([END])
    PARSE_ERROR --> END5([END])

    style START fill:#4CAF50,color:#fff
    style END1 fill:#f44336,color:#fff
    style END2 fill:#f44336,color:#fff
    style END3 fill:#4CAF50,color:#fff
    style END4 fill:#f44336,color:#fff
    style END5 fill:#f44336,color:#fff
    style INSERT fill:#2196F3,color:#fff
```

---

## 3. MQTT Real-time Data Flow (Alur Data MQTT)

```mermaid
flowchart TB
    START([START: Dashboard Load]) --> CHECK_CACHE{MQTT Client<br/>Cached?}

    subgraph MQTT_INIT["🔌 MQTT INITIALIZATION"]
        CHECK_CACHE -->|No| CREATE{{Create MQTT Client}}
        CHECK_CACHE -->|Yes| REUSE[Use Cached Client]
        CREATE --> CONFIG[/Config Input:<br/>Broker: 10.14.41.225<br/>Port: 1773<br/>User: admin/]
        CONFIG --> SET_CALLBACK[Set Callbacks:<br/>on_connect, on_message]
        SET_CALLBACK --> CONNECT[client.connect]
        CONNECT --> LOOP[client.loop_start]
        LOOP --> READY{{Client Ready}}
        REUSE --> READY
    end

    subgraph SUBSCRIBE["📡 SUBSCRIPTION"]
        READY --> ON_CONNECT[on_connect triggered]
        ON_CONNECT --> SUB[Subscribe to Topic:<br/>MaintenanceScheduling/+]
        SUB --> LISTEN([LISTENING...])
    end

    subgraph MESSAGE["📨 MESSAGE PROCESSING"]
        LISTEN --> RECEIVE[/Receive MQTT Message/]
        RECEIVE --> PARSE[Parse Payload:<br/>"Line A:45.5"]
        PARSE --> EXTRACT{{Extract:<br/>line = "Line A"<br/>weight = 45.5}}
        EXTRACT --> UPDATE_STATE[Update WeigherState]
    end

    subgraph THRESHOLD["⚖️ WEIGHT THRESHOLD"]
        UPDATE_STATE --> CHECK_WEIGHT{Check Weight}
        CHECK_WEIGHT -->|">= 45.0"| FULL[State = FULL]
        CHECK_WEIGHT -->|"<= 2.0"| EMPTY[State = EMPTY]
        CHECK_WEIGHT -->|"2.0-45.0"| FILLING[State = FILLING]
    end

    subgraph TRANSITION["🔄 STATE TRANSITION"]
        FULL & EMPTY & FILLING --> COMPARE{Previous State<br/>→ Current State}
        COMPARE -->|"EMPTY → FULL"| DETECTED[✅ Cycle Complete!]
        COMPARE -->|"Other"| NO_ACTION[No Action]
        NO_ACTION --> LISTEN
    end

    subgraph DB_UPDATE["💾 DATABASE UPDATE"]
        DETECTED --> MINUTE_CHECK{Logged This<br/>Minute?}
        MINUTE_CHECK -->|Yes| SKIP[Skip - Deduplicate]
        MINUTE_CHECK -->|No| UPDATE_SHIFT[(UPDATE<br/>shift_running_hours<br/>+1 minute)]
        UPDATE_SHIFT --> UPDATE_DAILY[(UPDATE<br/>daily_running_hours<br/>+1 minute)]
        UPDATE_DAILY --> LISTEN
        SKIP --> LISTEN
    end

    style START fill:#4CAF50,color:#fff
    style LISTEN fill:#2196F3,color:#fff
    style UPDATE_SHIFT fill:#9C27B0,color:#fff
    style UPDATE_DAILY fill:#9C27B0,color:#fff
```

---

## 4. Monte Carlo Prediction Flow (Alur Prediksi)

```mermaid
flowchart TB
    START([START: Prediction Request]) --> CALL[get_maintenance_schedule<br/>_monte_carlo]

    subgraph FETCH["📊 FETCH DATA"]
        CALL --> GET_MACHINES[(SELECT * FROM<br/>reliability_analysis<br/>WHERE status='Active')]
        GET_MACHINES --> LOOP_START{For Each<br/>Machine}
    end

    subgraph CALC_STATE["📈 CALCULATE CURRENT STATE"]
        LOOP_START -->|Next Machine| GET_ANALYSIS[/Read: Distribution,<br/>Parameters, Threshold/]
        GET_ANALYSIS --> GET_FAILURE[/Read: last_failure_date/]
        GET_FAILURE --> CALC_DB_HRS[(SELECT SUM running_hours<br/>FROM daily_running_hours<br/>WHERE date >= failure_date)]
        CALC_DB_HRS --> GAP_CHECK{Gap Between<br/>Failure & First<br/>DB Record?}
        GAP_CHECK -->|Yes| ESTIMATE[Estimate Gap:<br/>avg_daily × days]
        GAP_CHECK -->|No| NO_GAP{{gap_hours = 0}}
        ESTIMATE --> TOTAL{{total_hours =<br/>base + db + gap}}
        NO_GAP --> TOTAL
    end

    subgraph REMAINING["⏱️ REMAINING LIFE"]
        TOTAL --> CALC_REM[remaining =<br/>threshold - total]
        CALC_REM --> CHECK_REM{remaining > 0?}
        CHECK_REM -->|No| OVERDUE[/Output: OVERDUE<br/>Maintenance NOW!/]
        CHECK_REM -->|Yes| MC_START{{Start Monte Carlo}}
    end

    subgraph MONTE_CARLO["🎲 MONTE CARLO SIMULATION"]
        MC_START --> GET_POOL[(SELECT running_hours<br/>FROM daily_running_hours<br/>LIMIT 30+)]
        GET_POOL --> POOL_SIZE{Pool >= 30<br/>records?}
        POOL_SIZE -->|No| FALLBACK{{Use default<br/>8 hrs/day}}
        POOL_SIZE -->|Yes| USE_POOL{{Use actual pool}}
        FALLBACK --> SIM_INIT
        USE_POOL --> SIM_INIT{{n_sim = 1000<br/>results = array}}

        SIM_INIT --> SIM_LOOP{i <= 1000?}
        SIM_LOOP -->|Yes| INIT_VARS{{accumulated = 0<br/>days = 0}}
        INIT_VARS --> DAY_LOOP{accumulated <<br/>remaining?}
        DAY_LOOP -->|Yes| SAMPLE[Random Sample<br/>from pool]
        SAMPLE --> ADD[accumulated += sample<br/>days += 1]
        ADD --> DAY_LOOP
        DAY_LOOP -->|No| STORE[results[i] = days]
        STORE --> INC[i += 1]
        INC --> SIM_LOOP
        SIM_LOOP -->|No| MEDIAN[median_days =<br/>median of results]
    end

    subgraph RESULT["📋 BUILD RESULT"]
        MEDIAN --> CALC_DATE[predicted_date =<br/>today + median_days]
        OVERDUE --> ZERO{{days_left = 0}}
        ZERO --> CALC_DATE
        CALC_DATE --> CALC_REL[Calculate R(t)<br/>Current Reliability]
        CALC_REL --> STATUS{Days Left?}
        STATUS -->|"> 30"| SAFE[/Status: 🟢 SAFE/]
        STATUS -->|"14-30"| WARNING[/Status: 🟡 WARNING/]
        STATUS -->|"7-14"| ALERT[/Status: 🟠 ALERT/]
        STATUS -->|"< 7"| CRITICAL[/Status: 🔴 CRITICAL/]
        SAFE & WARNING & ALERT & CRITICAL --> APPEND[Append to Results]
        APPEND --> LOOP_START
        LOOP_START -->|All Done| SORT[Sort by days_left ASC]
        SORT --> RETURN[/Return Schedule DataFrame/]
        RETURN --> END([END])
    end

    style START fill:#4CAF50,color:#fff
    style END fill:#4CAF50,color:#fff
    style GET_MACHINES fill:#2196F3,color:#fff
    style CALC_DB_HRS fill:#2196F3,color:#fff
    style GET_POOL fill:#2196F3,color:#fff
```

---

## 5. Dashboard Display Flow (Alur Tampilan Dashboard)

```mermaid
flowchart TB
    START([START: show]) --> LOAD_CSS[Load CSS Styles]

    subgraph HEADER["🏢 HEADER"]
        LOAD_CSS --> LOAD_IMG[/Load Logo Images<br/>Convert to Base64/]
        LOAD_IMG --> DISPLAY_HEADER[/Display Header:<br/>Logos, Title, Subtitle/]
    end

    subgraph MQTT_SECTION["📡 MQTT STATUS"]
        DISPLAY_HEADER --> START_MQTT[[start_mqtt_client]]
        START_MQTT --> GET_STATE[/Read: WeigherState/]
        GET_STATE --> SHOW_CONN[/Display Connection<br/>Status Badge/]
    end

    subgraph KPI["📊 KPI CARDS"]
        SHOW_CONN --> COL_LAYOUT{{Create 4 Columns}}
        COL_LAYOUT --> CARD_A[/Display Line A:<br/>Weight, Status/]
        COL_LAYOUT --> CARD_B[/Display Line B:<br/>Weight, Status/]
        COL_LAYOUT --> CARD_C[/Display Line C:<br/>Weight, Status/]
        COL_LAYOUT --> CARD_D[/Display Line D:<br/>Weight, Status/]
    end

    subgraph MAIN["📈 MAIN CONTENT"]
        CARD_A & CARD_B & CARD_C & CARD_D --> LAYOUT{{2-Column Layout}}
        LAYOUT --> LEFT[Left Column 2/3]
        LAYOUT --> RIGHT[Right Column 1/3]
    end

    subgraph LEFT_COL["LEFT: ANALYSIS TABS"]
        LEFT --> TIMEFRAME[/Input: Timeframe<br/>Daily/Weekly/Monthly/]
        TIMEFRAME --> TABS{{Create 3 Tabs}}

        TABS --> TAB1["Tab 1: Running Hours"]
        TAB1 --> FETCH_HIST[(get_combined_history)]
        FETCH_HIST --> PLOT_LINE[/Display: Plotly<br/>Line Chart 4 Lines/]

        TABS --> TAB2["Tab 2: Reliability"]
        TAB2 --> SELECT_MACHINE[/Input: Select Machine/]
        SELECT_MACHINE --> GET_ANAL[(get_latest_analysis)]
        GET_ANAL --> CALC_CURR[Calculate Current<br/>Hours & Reliability]
        CALC_CURR --> PLOT_CURVE[/Display: Reliability<br/>Curve with Markers/]

        TABS --> TAB3["Tab 3: Jadwal"]
        TAB3 --> GET_SCHED[[get_maintenance_schedule<br/>_monte_carlo]]
        GET_SCHED --> SHOW_TABLE[/Display: Schedule<br/>DataFrame with Status/]
    end

    subgraph RIGHT_COL["RIGHT: FORECAST"]
        RIGHT --> FETCH_FC[(get_maintenance_forecast)]
        FETCH_FC --> SORT_PRI[Sort by Urgency]
        SORT_PRI --> LOOP_MC{For Each Machine}
        LOOP_MC --> CARD[/Display Card:<br/>Line, Days, Date,<br/>Status Color/]
        CARD --> LOOP_MC
        LOOP_MC -->|Done| DONE_RIGHT[Cards Complete]
    end

    subgraph REFRESH["🔄 AUTO REFRESH"]
        PLOT_LINE & PLOT_CURVE & SHOW_TABLE & DONE_RIGHT --> SLEEP[time.sleep 3s]
        SLEEP --> RERUN[st.rerun]
        RERUN --> START
    end

    style START fill:#4CAF50,color:#fff
    style FETCH_HIST fill:#2196F3,color:#fff
    style GET_ANAL fill:#2196F3,color:#fff
    style FETCH_FC fill:#2196F3,color:#fff
```

---

## 6. R Script Detail Flow (Alur Detail analysis.R)

```mermaid
flowchart TB
    START([START: Rscript analysis.R]) --> ARGS[/Input: Arguments<br/>input_file.xlsx/]

    subgraph READ_DATA["📥 READ DATA"]
        ARGS --> READ[/Read Excel:<br/>TGL. MULAI, TGL. SELESAI/]
        READ --> CHECK_ROWS{Rows >= 5?}
        CHECK_ROWS -->|No| ERROR[/Output: Error<br/>Insufficient data/]
        CHECK_ROWS -->|Yes| SORT[Sort by Date]
    end

    subgraph TBF_CALC["⏱️ TBF CALCULATION"]
        SORT --> CALC_GAPS[Calculate Gaps<br/>Between Failures]
        CALC_GAPS --> LOAD_RH[/Input: Read<br/>RunningHours.xlsx/]
        LOAD_RH --> FOR_GAP{For Each Gap}
        FOR_GAP -->|Next| CHECK_DATA{Actual Data<br/>Available?}
        CHECK_DATA -->|Yes| SUM_ACTUAL[Sum Daily Hours]
        CHECK_DATA -->|No| MC_SAMPLE[Monte Carlo<br/>Sample from Pool]
        SUM_ACTUAL --> STORE_TBF{{Store TBF}}
        MC_SAMPLE --> STORE_TBF
        STORE_TBF --> FOR_GAP
        FOR_GAP -->|Done| TBF_READY{{TBF Vector Ready}}
    end

    subgraph MTTR["🔧 MTTR"]
        TBF_READY --> CHECK_END{TGL. SELESAI<br/>Available?}
        CHECK_END -->|Yes| CALC_MTTR[MTTR = mean<br/>repair_time]
        CHECK_END -->|No| DEFAULT{{MTTR = 0}}
        CALC_MTTR --> SPLIT_DATA
        DEFAULT --> SPLIT_DATA
    end

    subgraph SPLIT["📊 SPLIT DATA"]
        SPLIT_DATA{{Split 80/20<br/>Train/Test}}
    end

    subgraph FIT["📈 DISTRIBUTION FITTING"]
        SPLIT_DATA --> FIT_N[fitdist: Normal]
        SPLIT_DATA --> FIT_LN[fitdist: Lognormal]
        SPLIT_DATA --> FIT_W[fitdist: Weibull]
        SPLIT_DATA --> FIT_E[fitdist: Exponential]
    end

    subgraph SELECT["🎯 MODEL SELECTION"]
        FIT_N & FIT_LN & FIT_W & FIT_E --> AD_TEST[Anderson-Darling<br/>Test Each]
        AD_TEST --> CALC_P[Calculate P-Values]
        CALC_P --> BEST_SELECT{Select Best:<br/>p > 0.05 AND<br/>Lowest AD}
        BEST_SELECT --> BEST{{Best Distribution<br/>Selected}}
    end

    subgraph METRICS["📋 CALCULATE METRICS"]
        BEST --> M_MTBF[MTBF = mean<br/>of distribution]
        M_MTBF --> M_MTTF[MTTF = MTBF - MTTR]
        M_MTTF --> M_CRIT[Critical Time:<br/>quantile 0.70<br/>where R = 30%]
    end

    subgraph ACCURACY["✅ ACCURACY"]
        M_CRIT --> PRED_TEST[Predict on<br/>Test Data]
        PRED_TEST --> A_MAPE[MAPE Calculation]
        PRED_TEST --> A_COV[Coverage Prob]
        PRED_TEST --> A_RMSE[RMSE Calculation]
        PRED_TEST --> A_MRE[MRE Calculation]
    end

    subgraph CURRENT["📍 CURRENT STATUS"]
        A_MAPE & A_COV & A_RMSE & A_MRE --> GET_LAST[Get Last Failure<br/>Date]
        GET_LAST --> MC_CURR[Monte Carlo:<br/>Current Hours]
        MC_CURR --> CALC_REL[R current =<br/>Reliability at t]
    end

    subgraph OUTPUT["📤 OUTPUT"]
        CALC_REL --> GEN_PDF[/Generate: PDF.png/]
        CALC_REL --> GEN_CDF[/Generate: CDF.png/]
        CALC_REL --> GEN_REL[/Generate: Reliability.png/]
        CALC_REL --> GEN_HAZ[/Generate: Hazard.png/]
        CALC_REL --> GEN_QQ[/Generate: QQ.png/]
        GEN_PDF & GEN_CDF & GEN_REL & GEN_HAZ & GEN_QQ --> PRINT[/Output: STDOUT<br/>DISTRIBUTION|weibull<br/>MTBF|1234.56<br/>...AD_TABLE.../]
        PRINT --> END([END])
    end

    ERROR --> END_ERR([END - Error])

    style START fill:#4CAF50,color:#fff
    style END fill:#4CAF50,color:#fff
    style END_ERR fill:#f44336,color:#fff
```

---

## 7. Database Operations Flow (Alur Database)

```mermaid
flowchart TB
    START([Database Operation]) --> GET_CONN{{get_connection}}

    subgraph CONNECT["🔌 CONNECTION"]
        GET_CONN --> CONFIG[/Config Input:<br/>host: localhost<br/>port: 3307<br/>db: predictiveMaintenance/]
        CONFIG --> MYSQL[(MySQL Connect)]
    end

    subgraph OPERATIONS["📝 OPERATIONS"]
        MYSQL --> OP_TYPE{Operation Type?}

        OP_TYPE -->|Query| QUERY[execute_query_df]
        QUERY --> EXEC_Q[cursor.execute<br/>sql, params]
        EXEC_Q --> FETCH[/cursor.fetchall/]
        FETCH --> DF[/Return: pandas<br/>DataFrame/]

        OP_TYPE -->|Insert/Update| WRITE[Execute DML]
        WRITE --> EXEC_W[cursor.execute<br/>sql, params]
        EXEC_W --> COMMIT[conn.commit]

        OP_TYPE -->|Update Daily| DAILY[update_daily_db]
        DAILY --> SHIFT_UPD[(UPDATE<br/>shift_running_hours<br/>+1 minute)]
        SHIFT_UPD --> DAY_UPD[(UPDATE<br/>daily_running_hours<br/>+1 minute)]
        DAY_UPD --> CALC_HRS[running_hours =<br/>minutes / 60]
    end

    subgraph QUERIES["🔍 SPECIFIC QUERIES"]
        DF --> Q1[[get_total_running_hours]]
        DF --> Q2[[get_db_running_hours_since]]
        DF --> Q3[[get_maintenance_forecast]]
        DF --> Q4[[get_machine_list]]
        DF --> Q5[[get_daily_hours_pool]]
    end

    subgraph CLOSE["🧹 CLEANUP"]
        Q1 & Q2 & Q3 & Q4 & Q5 --> CLOSE_CURSOR[cursor.close]
        COMMIT --> CLOSE_CURSOR
        CALC_HRS --> CLOSE_CURSOR
        CLOSE_CURSOR --> CLOSE_CONN[conn.close]
        CLOSE_CONN --> RETURN[/Return Result/]
        RETURN --> END([END])
    end

    style START fill:#4CAF50,color:#fff
    style END fill:#4CAF50,color:#fff
    style MYSQL fill:#2196F3,color:#fff
    style SHIFT_UPD fill:#9C27B0,color:#fff
    style DAY_UPD fill:#9C27B0,color:#fff
```

---

## 8. Complete System Architecture (Arsitektur Lengkap)

```mermaid
flowchart TB
    subgraph EXTERNAL["🌐 EXTERNAL SYSTEMS"]
        MQTT_BROKER[("MQTT Broker<br/>10.14.41.225")]
        EXCEL[("/Excel Files<br/>RunningHours.xlsx<br/>Failure Data/")]
        R_ENGINE[["R Engine<br/>Rscript"]]
    end

    subgraph PRESENTATION["🖥️ PRESENTATION LAYER"]
        MAIN["main.py"]
        DASH_UI[/"dashboard_ui.py<br/>Display Dashboard"/]
        ANAL_UI[/"analysis.py<br/>Input Forms"/]
        HIST_UI[/"history.py<br/>Display Records"/]
        STYLE["style.py<br/>CSS"]
    end

    subgraph BUSINESS["⚙️ BUSINESS LOGIC"]
        MC{{Monte Carlo<br/>monte_carlo.py}}
        RELIABILITY[Reliability<br/>Calculator]
        ALERT{{Alert System<br/>SAFE/WARNING/<br/>ALERT/CRITICAL}}
    end

    subgraph SERVICES["🔧 SERVICES"]
        MQTT_SVC["mqtt_service.py"]
        DB_SVC["database.py"]
    end

    subgraph DATA["💾 DATA LAYER"]
        MYSQL[("MySQL<br/>predictiveMaintenance")]
        T1[["reliability_analysis"]]
        T2[["daily_running_hours"]]
        T3[["shift_running_hours"]]
    end

    %% External connections
    MQTT_BROKER <-->|"Weight Data"| MQTT_SVC
    EXCEL -->|"Read"| ANAL_UI
    EXCEL -->|"Read"| R_ENGINE
    R_ENGINE <-->|"Execute"| ANAL_UI

    %% Presentation layer
    MAIN --> DASH_UI
    MAIN --> ANAL_UI
    MAIN --> HIST_UI
    STYLE -.-> DASH_UI
    STYLE -.-> ANAL_UI
    STYLE -.-> HIST_UI

    %% Business logic
    DASH_UI --> MC
    DASH_UI --> MQTT_SVC
    ANAL_UI --> MC
    ANAL_UI --> DB_SVC
    HIST_UI --> DB_SVC

    MC --> DB_SVC
    MC --> RELIABILITY
    RELIABILITY --> ALERT

    %% Data layer
    MQTT_SVC --> DB_SVC
    DB_SVC <--> MYSQL
    MYSQL --- T1
    MYSQL --- T2
    MYSQL --- T3

    style MQTT_BROKER fill:#FF9800,color:#fff
    style EXCEL fill:#4CAF50,color:#fff
    style R_ENGINE fill:#9C27B0,color:#fff
    style MYSQL fill:#2196F3,color:#fff
```

---

## 9. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    RELIABILITY_ANALYSIS {
        int id PK "Auto Increment"
        timestamp created_at "Analysis timestamp"
        varchar machine_name "Machine identifier"
        varchar line FK "Production line"
        varchar area "Location/area"
        varchar best_distribution "weibull|normal|lognormal|exp"
        float weibull_beta "Shape parameter"
        float weibull_eta "Scale parameter"
        float normal_mean "Mean"
        float normal_sd "Std deviation"
        float lognormal_meanlog "Log mean"
        float lognormal_sdlog "Log std dev"
        float exponential_rate "Rate lambda"
        float mtbf_hours "Mean Time Between Failures"
        float mttr_hours "Mean Time To Repair"
        float mttf_hours "Mean Time To Failure"
        float failure_threshold_hours "Critical R=30%"
        float current_running_hours "Hours at analysis"
        float remaining_life_hours "RUL"
        datetime last_failure_date "Last failure"
        varchar status "Active or Archived"
    }

    DAILY_RUNNING_HOURS {
        int id PK "Auto Increment"
        varchar line FK "Production line"
        date date UK "Record date"
        float running_minutes "Daily minutes"
        float running_hours "Daily hours"
        int total_production "Production count"
    }

    SHIFT_RUNNING_HOURS {
        int id PK "Auto Increment"
        varchar line FK "Production line"
        date date UK "Record date"
        int shift UK "1=Night 2=Morning 3=Afternoon"
        float running_minutes "Shift minutes"
        float running_hours "Shift hours"
    }

    RELIABILITY_ANALYSIS ||--o{ DAILY_RUNNING_HOURS : "line"
    RELIABILITY_ANALYSIS ||--o{ SHIFT_RUNNING_HOURS : "line"
    DAILY_RUNNING_HOURS ||--|{ SHIFT_RUNNING_HOURS : "aggregates"
```

---

## Cara Menggunakan Flowchart

### Mermaid Live Editor:
1. Buka [https://mermaid.live/](https://mermaid.live/)
2. Copy salah satu kode diagram (bagian dalam ```mermaid ... ```)
3. Paste ke panel kiri editor
4. Download sebagai PNG/SVG dari menu

### Notasi yang Digunakan:
| Simbol | Kode Mermaid | Arti |
|--------|--------------|------|
| Stadium | `([text])` | Start/End Terminal |
| Rectangle | `[text]` | Process |
| Parallelogram | `[/text/]` | Input/Output |
| Diamond | `{text}` | Decision |
| Hexagon | `{{text}}` | Preparation/Init |
| Cylinder | `[(text)]` | Database |
| Subroutine | `[[text]]` | Predefined Process |
