import streamlit as st
import pandas as pd
import os
import subprocess
import mysql.connector
import re
import math
from datetime import datetime
from utils.database import MYSQL_CONFIG, get_db_running_hours_since, get_unique_values, check_duplicate_analysis
from components import style

# Path Konfigurasi
TEMP_DIR = "temp_data"
PLOT_DIR = "plots"
R_SCRIPT_NAME = "analysis.R"
R_PATHS = [
    r"C:\Program Files\R\R-4.5.2\bin\x64\Rscript.exe",
    "/opt/homebrew/bin/Rscript",
    "/usr/local/bin/Rscript",
    "/usr/bin/Rscript"
]

def get_r_path():
    for p in R_PATHS:
        if os.path.exists(p):
            return p
    return "Rscript" # Fallback to system command

def calculate_reliability(t, dist, params):
    try:
        if t <= 0: return 1.0
        
        if dist == 'weibull':
            beta = float(params.get('w_beta') or 0)
            eta = float(params.get('w_eta') or 0)
            if eta > 0: return math.exp(-((t/eta)**beta))
            
        elif dist == 'exponential':
            rate = float(params.get('e_rate') or 0)
            return math.exp(-rate * t)
            
        elif dist == 'normal':
            mu = float(params.get('n_mean') or 0)
            sigma = float(params.get('n_sd') or 0)
            if sigma > 0:
                z = (t - mu) / (sigma * math.sqrt(2))
                return 0.5 * math.erfc(z)
                
        elif dist == 'lognormal':
            mu_log = float(params.get('l_mean') or 0)
            sd_log = float(params.get('l_sd') or 0)
            if sd_log > 0:
                z = (math.log(t) - mu_log) / (sd_log * math.sqrt(2))
                return 0.5 * math.erfc(z)
                
    except Exception:
        return 0.0
    return 0.0

def save_reliability_data(machine, line, area, dist, p, mtbf, mttr, mttf, critical_time, current_run_snapshot=0.0, last_failure_date=None):
    try:
        # 1. Ambil Total Jam Jalan Saat Ini (Snapshot dari R)
        # current_run_snapshot is passed from R result

        # 2. Hitung RUL Statis
        rul_snapshot = critical_time - current_run_snapshot

        conn = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = conn.cursor()

        # 2.5 Hapus Data Lama (Opsional: Jika ingin perilaku replace/overwrite)
        # Menghapus data lama untuk mesin & line yang sama agar tidak menumpuk
        delete_query = "DELETE FROM reliability_analysis WHERE machine_name = %s AND line = %s"
        cursor.execute(delete_query, (machine, line))

        # 3. Query INSERT (Updated with Area, MTTR, MTTF, last_failure_date)
        query = """
            INSERT INTO reliability_analysis
            (machine_name, line, area, best_distribution, weibull_beta, weibull_eta,
             normal_mean, normal_sd, lognormal_meanlog, lognormal_sdlog,
             exponential_rate, mtbf_hours, mttr_hours, mttf_hours, failure_threshold_hours,
             current_running_hours, remaining_life_hours, last_failure_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        vals = (
            machine, line, area, dist,
            p["w_beta"], p["w_eta"], p["n_mean"], p["n_sd"],
            p["l_mean"], p["l_sd"], p["e_rate"],
            mtbf, mttr, mttf,
            critical_time,
            current_run_snapshot,
            rul_snapshot,
            last_failure_date
        )

        cursor.execute(query, vals)
        conn.commit()
        conn.close()
        st.success("Data berhasil disimpan ke database!")

    except Exception as e:
        st.error(f"DB Save Error: {e}")

def run_r_analysis(input_path):
    r_exec = get_r_path()
    cmd = [r_exec, R_SCRIPT_NAME, input_path]
    status = st.status("Menjalankan R...", expanded=True)
    
    results = None
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            output = result.stdout
            
            dist_match = re.search(r"DISTRIBUTION\|(.+)", output)
            mtbf_match = re.search(r"MTBF\|(.+)", output)
            
            if dist_match and mtbf_match:
                dist = dist_match.group(1).strip()
                mtbf = float(mtbf_match.group(1))
                
                crit_match = re.search(r"CRITICAL_TIME_30\|(.+)", output)
                critical_time = float(crit_match.group(1)) if crit_match else (mtbf * 0.8) 
                
                mttr_match = re.search(r"MTTR\|(.+)", output)
                mttr = float(mttr_match.group(1)) if mttr_match else 0
                
                mttf_match = re.search(r"MTTF\|(.+)", output)
                mttf = float(mttf_match.group(1)) if mttf_match else mtbf

                # Accuracy Metrics
                agg_mape = re.search(r"AGG_MAPE\|(.+)", output)
                cov_prob = re.search(r"COVERAGE_PROB\|(.+)", output)
                rmse = re.search(r"RMSE\|(.+)", output)
                mre = re.search(r"MEAN_REL_ERROR\|(.+)", output)
                
                # New: Current Status from R
                curr_run = re.search(r"CURRENT_RUNNING_HOURS\|(.+)", output)
                curr_rel = re.search(r"CURRENT_RELIABILITY\|(.+)", output)
                last_fail = re.search(r"LAST_FAILURE_DATE\|(.+)", output)

                current_status = {
                    "running_hours": float(curr_run.group(1)) if curr_run else 0.0,
                    "reliability": float(curr_rel.group(1)) if curr_rel else 0.0,
                    "last_failure_date": last_fail.group(1).strip() if last_fail else None
                }
                
                metrics = {
                    "AGG_MAPE": float(agg_mape.group(1)) if agg_mape else 0,
                    "COVERAGE_PROB": float(cov_prob.group(1)) if cov_prob else 0,
                    "RMSE": float(rmse.group(1)) if rmse else 0,
                    "MRE": float(mre.group(1)) if mre else 0
                }

                # AD Table Parsing
                ad_table = []
                ad_start = output.find("=== AD_TABLE_START ===")
                ad_end = output.find("=== AD_TABLE_END ===")
                if ad_start != -1 and ad_end != -1:
                    # Extract lines between markers
                    raw_content = output[ad_start+len("=== AD_TABLE_START ==="):ad_end].strip()
                    if raw_content:
                        for line in raw_content.split('\n'):
                            parts = line.strip().split('|')
                            if len(parts) >= 3:
                                try:
                                    ad_table.append({
                                        "Distribusi": parts[0],
                                        "AD Statistic": float(parts[1]),
                                        "P-Value": float(parts[2])
                                    })
                                except:
                                    pass

                # MLE Table Parsing (all distributions)
                mle_table = []
                mle_start = output.find("=== MLE_TABLE_START ===")
                mle_end = output.find("=== MLE_TABLE_END ===")
                if mle_start != -1 and mle_end != -1:
                    raw_content = output[mle_start+len("=== MLE_TABLE_START ==="):mle_end].strip()
                    if raw_content:
                        def parse_val(v):
                            v = str(v).strip()
                            if v.upper() == "NA" or v == "":
                                return None
                            try:
                                return float(v)
                            except:
                                return None

                        for line in raw_content.split('\n'):
                            parts = line.strip().split('|')
                            if len(parts) >= 5:
                                try:
                                    dist_name = parts[0].strip()
                                    p1 = parse_val(parts[1])
                                    p2 = parse_val(parts[2])

                                    row = {
                                        "Distribusi": dist_name,
                                        "Mean (μ)": None,
                                        "SD (σ)": None,
                                        "Meanlog": None,
                                        "SDlog": None,
                                        "Shape (β)": None,
                                        "Scale (η)": None,
                                        "Rate (λ)": None
                                    }

                                    if dist_name == "Normal":
                                        row["Mean (μ)"] = p1
                                        row["SD (σ)"] = p2
                                    elif dist_name == "Lognormal":
                                        row["Meanlog"] = p1
                                        row["SDlog"] = p2
                                    elif dist_name == "Weibull":
                                        row["Shape (β)"] = p1
                                        row["Scale (η)"] = p2
                                    elif dist_name == "Exponential":
                                        row["Rate (λ)"] = p1

                                    mle_table.append(row)
                                except:
                                    pass

                params = {k: None for k in ["w_beta", "w_eta", "n_mean", "n_sd", "l_mean", "l_sd", "e_rate"]}
                
                wb = re.search(r"WEIBULL_BETA\|(.+)", output)
                if wb: params["w_beta"] = float(wb.group(1))
                we = re.search(r"WEIBULL_ETA\|(.+)", output)
                if we: params["w_eta"] = float(we.group(1))
                
                nm = re.search(r"NORMAL_MEAN\|(.+)", output)
                if nm: params["n_mean"] = float(nm.group(1))
                ns = re.search(r"NORMAL_SD\|(.+)", output)
                if ns: params["n_sd"] = float(ns.group(1))
                
                lm = re.search(r"LOGNORMAL_MEANLOG\|(.+)", output)
                if lm: params["l_mean"] = float(lm.group(1))
                ls = re.search(r"LOGNORMAL_SDLOG\|(.+)", output)
                if ls: params["l_sd"] = float(ls.group(1))
                
                er = re.search(r"EXPONENTIAL_RATE\|(.+)", output)
                if er: params["e_rate"] = float(er.group(1))

                results = {
                    "dist": dist,
                    "mtbf": mtbf,
                    "mttr": mttr,
                    "mttf": mttf,
                    "critical_time": critical_time,
                    "params": params,
                    "metrics": metrics,
                    "ad_table": ad_table,
                    "mle_table": mle_table,
                    "current_status": current_status
                }
                status.update(label="Analisis Selesai!", state="complete", expanded=False)
            else:
                status.write(output)
                status.update(label="Gagal Parsing", state="error")
        else:
            st.error(result.stderr)
            status.update(label="R Error", state="error")
    except Exception as e:
        st.error(f"Sys Error: {e}")
        
    return results

def show():
    style.load_css()
    st.header("Analisis Baru")
    
    # --- INPUT SECTION ---
    col1, col2, col3 = st.columns(3)
    
    with col1:
        machines = get_unique_values("machine_name")
        m_opt = st.selectbox("Mesin", ["-- Pilih --"] + machines + ["Tambah Baru..."])
        machine_input = st.text_input("Nama Mesin Baru") if m_opt == "Tambah Baru..." else (m_opt if m_opt != "-- Pilih --" else "")
        
    with col2:
        lines = get_unique_values("line")
        l_opt = st.selectbox("Line", ["-- Pilih --"] + lines + ["Tambah Baru..."])
        line_input = st.text_input("Nama Line Baru") if l_opt == "Tambah Baru..." else (l_opt if l_opt != "-- Pilih --" else "")

    with col3:
        areas = get_unique_values("area")
        a_opt = st.selectbox("Area", ["-- Pilih --"] + areas + ["Tambah Baru..."])
        area_input = st.text_input("Nama Area Baru") if a_opt == "Tambah Baru..." else (a_opt if a_opt != "-- Pilih --" else "")

    uploaded = st.file_uploader("Upload Data Excel", type=['xlsx'])
    
    if uploaded and machine_input and line_input and area_input:
        if not os.path.exists(TEMP_DIR): os.makedirs(TEMP_DIR)
        path = os.path.join(TEMP_DIR, "temp.xlsx")
        with open(path, "wb") as f: f.write(uploaded.getbuffer())
        
        if st.button("Mulai Analisis"):
            # Run Analysis
            res = run_r_analysis(path)
            
            if res:
                # Store results in session state to persist after rerun/interaction
                st.session_state['analysis_results'] = res
                st.session_state['analysis_inputs'] = {
                    "machine": machine_input,
                    "line": line_input,
                    "area": area_input
                }
    
    # --- RESULT SECTION ---
    if 'analysis_results' in st.session_state:
        res = st.session_state['analysis_results']
        inputs = st.session_state.get('analysis_inputs', {})
        
        st.divider()
        st.subheader("Hasil Analisis")
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("MTBF (Mean Time Between Failures)", f"{res['mtbf']:.2f} Jam")
        c2.metric("MTTR (Mean Time To Repair)", f"{res['mttr']:.2f} Jam")
        c3.metric("MTTF (Mean Time To Failure)", f"{res['mttf']:.2f} Jam")
        c4.metric("Reliability 30% (Critical Time)", f"{res['critical_time']:.2f} Jam")
        
        # --- Status Saat Ini (DB ONLY) ---
        # Use running hours from database after last failure/repair date.
        last_failure_date_str = res.get('current_status', {}).get('last_failure_date')
        last_failure_date = None
        if last_failure_date_str:
            try:
                last_failure_date = datetime.strptime(last_failure_date_str, "%Y-%m-%d %H:%M:%S")
            except:
                try:
                    last_failure_date = datetime.strptime(last_failure_date_str, "%Y-%m-%d")
                except:
                    pass

        curr_hours = get_db_running_hours_since(inputs.get('line'), last_failure_date) if last_failure_date else 0.0
        if not last_failure_date:
            st.warning("Tanggal selesai kerusakan terakhir tidak ditemukan, Current Running Hours dihitung 0.")
        
        # Recalculate Reliability based on new Total Hours
        # We need to reuse calculate_reliability function logic or call it
        curr_rel = calculate_reliability(curr_hours, res['dist'], res['params'])
        
        rem_life = res['critical_time'] - curr_hours
        
        st.markdown("##### Status Mesin (Live)")
        cs1, cs2, cs3 = st.columns(3)
        
        help_text = "Sumber: total running hours database sejak waktu selesai kerusakan terakhir."
        cs1.metric("Current Running Hours", f"{curr_hours:.2f} Jam", help=help_text)
        cs2.metric("Current Reliability", f"{curr_rel:.2%}", delta="Model Baru")
        cs3.metric("Est. Sisa Umur", f"{rem_life:.2f} Jam", delta_color="normal" if rem_life > 0 else "inverse")
        
        st.info(f"Distribusi Terbaik: **{res['dist']}**")
        
        # MLE Table Display (all distributions)
        if 'mle_table' in res and res['mle_table']:
            with st.expander("Tabel Parameter MLE (Semua Distribusi)", expanded=True):
                mle_df = pd.DataFrame(res['mle_table'])
                for col in mle_df.columns:
                    if col != "Distribusi":
                        mle_df[col] = mle_df[col].apply(lambda x: "-" if pd.isna(x) else f"{float(x):.6f}")
                st.dataframe(mle_df, width="stretch", hide_index=True)

        # AD Table Display
        if 'ad_table' in res and res['ad_table']:
            with st.expander("Tabel Perbandingan Distribusi (AD & P-Value)", expanded=True):
                ad_df = pd.DataFrame(res['ad_table'])
                # Format numbers
                ad_df['AD Statistic'] = ad_df['AD Statistic'].apply(lambda x: f"{x:.4f}")
                ad_df['P-Value'] = ad_df['P-Value'].apply(lambda x: f"{x:.4f}")
                st.dataframe(ad_df, width="stretch", hide_index=True)

        with st.expander("Metrik Akurasi (Test Data 20%)", expanded=True):
            m1, m2, m3 = st.columns(3)
            # Safe access to metrics with defaults
            agg_mape_val = res['metrics'].get('AGG_MAPE', 0)
            cov_prob_val = res['metrics'].get('COVERAGE_PROB', 0)
            rmse_val = res['metrics'].get('RMSE', 0)
            
            m1.metric("Aggregate MAPE", f"{agg_mape_val:.2f}%", help="Sum(|Error|) / Sum(Actual)")
            m2.metric("Coverage Probability", f"{cov_prob_val:.2f}%", help="% Actual Data in 95% CI")
            m3.metric("RMSE (Hours)", f"{rmse_val:.2f}", help="Root Mean Square Error")

        # Check for duplicates
        is_duplicate = check_duplicate_analysis(inputs['machine'], inputs['line'], inputs['area'])
        if is_duplicate:
            st.warning(f"⚠️ Data untuk {inputs['machine']} - {inputs['line']} - {inputs['area']} sudah ada! Menyimpan akan menimpa data lama (Add New Record).")
        
        if st.button("Simpan Analisis ke Database"):
            # Save the total calculated hours (DB only since last failure date)
            save_reliability_data(
                inputs['machine'], inputs['line'], inputs['area'],
                res['dist'], res['params'],
                res['mtbf'], res['mttr'], res['mttf'], res['critical_time'],
                current_run_snapshot=curr_hours,
                last_failure_date=last_failure_date
            )
        
        # --- SHOW PLOTS ---
        # Show plots only if analysis results are present
        st.subheader("Visualisasi")
        tabs = st.tabs(["PDF", "CDF", "Reliability", "Hazard", "QQ Plot"])
        
        def show_plot(tab, filename):
            path = os.path.join(PLOT_DIR, filename)
            if os.path.exists(path):
                # Read as bytes to avoid caching issues
                with open(path, "rb") as f:
                    tab.image(f.read())
            else:
                tab.warning(f"Plot {filename} tidak ditemukan.")

        show_plot(tabs[0], "PDF.png")
        show_plot(tabs[1], "CDF.png")
        show_plot(tabs[2], "Reliability.png")
        show_plot(tabs[3], "Hazard.png")
        show_plot(tabs[4], "QQ.png")
