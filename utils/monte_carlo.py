import math
import numpy as np
import pandas as pd
import streamlit as st
import os
from datetime import datetime, timedelta
from utils.database import (
    execute_query_df,
    get_db_running_hours_since,
    get_daily_hours_pool_from_db,
    get_daily_hours_stats_from_db
)

# =====================================================
# PENTING: PEMISAHAN PENGGUNAAN DATA
# =====================================================
# 1. DATA EXCEL (RunningHours.xlsx) - HANYA untuk ANALISIS
#    - Digunakan di analysis.R untuk Monte Carlo TBF normalization
#    - TIDAK digunakan untuk prediksi harian
#
# 2. DATA DATABASE (daily_running_hours) - HANYA untuk PREDIKSI
#    - Digunakan untuk Monte Carlo prediksi maintenance
#    - Update real-time dari MQTT
#    - Digunakan setiap hari untuk update prediksi
# =====================================================

# File Path Configuration (untuk backward compatibility di analysis.py)
EXCEL_PATH = "RunningHours.xlsx"


# =====================================================
# FUNGSI UNTUK ANALISIS (Menggunakan EXCEL)
# Fungsi ini HANYA digunakan saat melakukan analisis baru
# =====================================================

@st.cache_data
def load_historical_data_from_excel():
    """
    Load and process RunningHours.xlsx.
    HANYA DIGUNAKAN UNTUK ANALISIS, BUKAN PREDIKSI HARIAN.

    Returns a dictionary of daily hours list for each line.
    """
    if not os.path.exists(EXCEL_PATH):
        return {}

    try:
        df = pd.read_excel(EXCEL_PATH)

        col_map = {
            "Mesin Urea IB\nA": "Line A",
            "Mesin Urea IB\nB": "Line B",
            "Mesin Urea IB\nC": "Line C",
            "Mesin Urea IB\nD": "Line D"
        }

        df = df.rename(columns=col_map)
        df['Tanggal'] = pd.to_datetime(df['Tanggal'])

        daily_df = df.groupby('Tanggal')[['Line A', 'Line B', 'Line C', 'Line D']].sum().reset_index()

        history_pool = {
            "Line A": daily_df['Line A'].dropna().tolist(),
            "Line B": daily_df['Line B'].dropna().tolist(),
            "Line C": daily_df['Line C'].dropna().tolist(),
            "Line D": daily_df['Line D'].dropna().tolist()
        }

        return history_pool

    except Exception as e:
        print(f"Error loading Excel: {e}")
        return {}


def get_last_excel_date():
    """
    Get the maximum date from RunningHours.xlsx.
    HANYA DIGUNAKAN UNTUK ANALISIS.
    """
    if not os.path.exists(EXCEL_PATH):
        return None
    try:
        df = pd.read_excel(EXCEL_PATH)
        if 'Tanggal' in df.columns:
            return pd.to_datetime(df['Tanggal']).max()
    except:
        pass
    return None


def simulate_gap_hours(line_name, start_date, end_date, num_simulations=100):
    """
    Simulate running hours for a gap period using Monte Carlo.
    HANYA DIGUNAKAN SAAT ANALISIS untuk mengisi gap antara data Excel dan hari ini.

    Args:
        line_name: Line identifier
        start_date: Start date of gap
        end_date: End date of gap
        num_simulations: Number of MC simulations

    Returns:
        Estimated running hours for the gap period
    """
    if not start_date or not end_date or start_date >= end_date:
        return 0.0

    days_gap = (end_date - start_date).days
    if days_gap <= 0:
        return 0.0

    # Use Excel data for gap simulation (analysis phase only)
    history_pool = load_historical_data_from_excel()
    daily_samples = history_pool.get(line_name, [])

    if not daily_samples:
        return 0.0

    daily_samples = [x for x in daily_samples if x >= 0]

    simulated_totals = []
    for _ in range(num_simulations):
        random_days = np.random.choice(daily_samples, size=days_gap)
        total_hours = np.sum(random_days)
        simulated_totals.append(total_hours)

    return float(np.median(simulated_totals))


# =====================================================
# FUNGSI UNTUK PREDIKSI HARIAN (Menggunakan DATABASE)
# Fungsi ini digunakan setiap hari untuk update prediksi
# =====================================================

def run_monte_carlo_prediction_from_db(line_name, remaining_hours, reference_datetime=None, num_simulations=1000):
    """
    Predict days until maintenance using Monte Carlo sampling from DATABASE.
    INI ADALAH FUNGSI PREDIKSI UTAMA - MENGGUNAKAN DATA DB, BUKAN EXCEL.

    Args:
        line_name: Line identifier (e.g., "Line A")
        remaining_hours: Remaining hours until critical threshold
        num_simulations: Number of MC simulations

    Returns:
        Estimated days until maintenance (median of simulations)
    """
    start_date = None
    if reference_datetime is not None:
        if hasattr(reference_datetime, "date"):
            start_date = reference_datetime.date()
        else:
            start_date = reference_datetime

    # Get daily hours pool from DATABASE (after reference date)
    daily_samples = get_daily_hours_pool_from_db(line_name, start_date=start_date)

    # Fallback to all lines if specific line has insufficient data
    if len(daily_samples) < 10:
        daily_samples = get_daily_hours_pool_from_db(None, start_date=start_date)  # All lines

    # If still no data, use statistical fallback
    if not daily_samples or len(daily_samples) < 5:
        stats = get_daily_hours_stats_from_db(line_name, start_date=start_date)
        if stats['count'] > 0 and stats['mean'] > 0:
            # Use mean daily usage for simple estimate
            return int(remaining_hours / stats['mean'])
        else:
            # Ultimate fallback: assume 8 hours/day
            return int(remaining_hours / 8)

    # Filter out zero/negative values
    daily_samples = [x for x in daily_samples if x > 0]

    if not daily_samples:
        return int(remaining_hours / 8)  # Fallback

    simulated_days = []

    for _ in range(num_simulations):
        accumulated = 0
        days = 0
        # Limit max days to avoid infinite loop (5 years)
        while accumulated < remaining_hours and days < 1825:
            daily_usage = np.random.choice(daily_samples)
            accumulated += daily_usage
            days += 1
        simulated_days.append(days)

    return int(np.median(simulated_days))


def get_maintenance_schedule_monte_carlo():
    """
    Generate maintenance schedule for all machines using Monte Carlo.
    PREDIKSI MENGGUNAKAN DATA DATABASE (BUKAN EXCEL).

    Includes Alert System:
    - > 30 days: SAFE (Green)
    - 14-30 days: WARNING (Yellow)
    - 7-14 days: ALERT (Orange)
    - < 7 days: CRITICAL (Red)
    """
    # 1. Get all machines and their thresholds from DB
    query = """
        SELECT
            ra.machine_name,
            ra.line,
            ra.failure_threshold_hours as critical_time,
            ra.mtbf_hours,
            ra.created_at,
            ra.last_failure_date,
            ra.best_distribution,
            ra.weibull_beta, ra.weibull_eta,
            ra.normal_mean, ra.normal_sd,
            ra.lognormal_meanlog, ra.lognormal_sdlog,
            ra.exponential_rate,
            ra.current_running_hours
        FROM reliability_analysis ra
        WHERE ra.id IN (
            SELECT MAX(id) FROM reliability_analysis GROUP BY machine_name, line
        )
    """
    machines = execute_query_df(query)

    schedule = []

    for _, row in machines.iterrows():
        line = row['line']
        machine = row['machine_name']
        critical_time = row['critical_time']
        created_at = row['created_at']

        # Use last_failure_date if available, otherwise fall back to created_at
        last_failure_date = row.get('last_failure_date')
        reference_date = last_failure_date if last_failure_date and pd.notna(last_failure_date) else created_at

        if not critical_time or critical_time <= 0:
            continue

        # 2. Calculate Current Running Hours (FROM DATABASE ONLY)
        # Base hours = 0 (we start fresh from last failure date)
        # All hours come from DB after last failure
        base_hours = 0.0
        added_hours = get_db_running_hours_since(line, reference_date)
        current_hours = base_hours + added_hours

        # 3. Calculate Remaining Life
        remaining = critical_time - current_hours

        # 4. Calculate Current Reliability
        current_reliability = 0.0
        try:
            t = current_hours
            d_type = row.get('best_distribution')
            if d_type == 'weibull':
                beta = float(row.get('weibull_beta') or 0)
                eta = float(row.get('weibull_eta') or 0)
                if eta > 0:
                    current_reliability = math.exp(-((t/eta)**beta))
            elif d_type == 'exponential':
                rate = float(row.get('exponential_rate') or 0)
                if rate > 0:
                    current_reliability = math.exp(-(rate * t))
            elif d_type == 'normal':
                mean = float(row.get('normal_mean') or 0)
                sd = float(row.get('normal_sd') or 0)
                if sd > 0:
                    current_reliability = 1 - (0.5 * (1 + math.erf((t - mean) / (sd * math.sqrt(2)))))
            elif d_type == 'lognormal':
                meanlog = float(row.get('lognormal_meanlog') or 0)
                sdlog = float(row.get('lognormal_sdlog') or 0)
                if sdlog > 0 and t > 0:
                    current_reliability = 1 - (0.5 * (1 + math.erf((math.log(t) - meanlog) / (sdlog * math.sqrt(2)))))
                elif t <= 0:
                    current_reliability = 1.0
        except Exception as e:
            print(f"Error calc reliability: {e}")
            current_reliability = 0.0

        # 5. MONTE CARLO PREDICTION (USING DATABASE DATA)
        if remaining > 0:
            days_until_maintenance = run_monte_carlo_prediction_from_db(
                line, remaining, reference_datetime=reference_date
            )
        else:
            days_until_maintenance = 0

        # 6. Determine Predicted Date
        if days_until_maintenance > 0:
            pred_date = datetime.now() + timedelta(days=days_until_maintenance)
            pred_date_str = pred_date.strftime("%Y-%m-%d")
        else:
            pred_date_str = "Overdue / Immediate"

        # 7. Determine Status
        status = "SAFE"
        color = "green"

        if days_until_maintenance <= 7:
            status = "CRITICAL"
            color = "red"
        elif days_until_maintenance <= 14:
            status = "ALERT"
            color = "orange"
        elif days_until_maintenance <= 30:
            status = "WARNING"
            color = "gold"

        # Format reference date for display
        ref_date_str = reference_date.strftime("%Y-%m-%d") if hasattr(reference_date, 'strftime') else str(reference_date)[:10]

        schedule.append({
            "Machine": machine,
            "Line": line,
            "Last Failure": ref_date_str,
            "Current Run (Hrs)": f"{current_hours:.1f}",
            "Reliability (%)": f"{current_reliability:.1%}",
            "Critical Limit (Hrs)": f"{critical_time:.1f}",
            "Remaining (Hrs)": f"{remaining:.1f}",
            "Predicted Maintenance": pred_date_str,
            "Est. Days Left": days_until_maintenance,
            "Status": status,
            "_color": color
        })

    return pd.DataFrame(schedule)


# =====================================================
# LEGACY FUNCTION (Untuk backward compatibility)
# =====================================================

def run_monte_carlo_simulation(line_name, remaining_hours, num_simulations=1000):
    """
    DEPRECATED: Use run_monte_carlo_prediction_from_db instead.
    This function is kept for backward compatibility but now uses DB data.
    """
    return run_monte_carlo_prediction_from_db(line_name, remaining_hours, None, num_simulations)
