import mysql.connector
import pandas as pd
import numpy as np
import hashlib
from datetime import datetime, timedelta

# ================= KONFIGURASI =================
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "predictiveMaintenance",
    "port": 3307,
    # More robust for PyInstaller builds on Windows:
    # avoids missing native auth plugin module in frozen executables.
    "use_pure": True
}

def get_connection():
    return mysql.connector.connect(**MYSQL_CONFIG)

def init_db():
    """Initialize database tables if they don't exist."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Table for shift running hours
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS shift_running_hours (
                id INT AUTO_INCREMENT PRIMARY KEY,
                line VARCHAR(50) NOT NULL,
                date DATE NOT NULL,
                shift INT NOT NULL COMMENT '1: 23-07, 2: 07-15, 3: 15-23',
                running_minutes FLOAT DEFAULT 0,
                running_hours FLOAT DEFAULT 0,
                UNIQUE KEY unique_line_date_shift (line, date, shift)
            )
        """)
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Init DB Error: {e}")

# Call init on module load (safe for streamit?)
# Better to call it lazily or manually.
# For now, we rely on the app logic to work, but let's call it once in main.py or just here.
init_db()

def execute_query_df(query, params=None):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        rows = cursor.fetchall()
        conn.close()
        return pd.DataFrame(rows)
    except Exception as e:
        print(f"Query Error: {e}")
        return pd.DataFrame()


def delete_reliability_analysis_by_ids(ids):
    """
    Delete reliability analysis records by a list of IDs.

    Returns:
        Number of deleted rows.
    """
    try:
        if not ids:
            return 0

        conn = get_connection()
        cursor = conn.cursor()

        # Ensure all IDs are integers before sending to SQL.
        safe_ids = [int(x) for x in ids]
        placeholders = ",".join(["%s"] * len(safe_ids))
        query = f"DELETE FROM reliability_analysis WHERE id IN ({placeholders})"
        cursor.execute(query, tuple(safe_ids))

        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        return deleted_count
    except Exception as e:
        print(f"Delete Error: {e}")
        return 0

def get_total_running_hours(line_name, start_date=None):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # 1. Hitung jam dari Database (daily_running_hours)
        db_hours = 0.0
        if start_date:
            query_db = "SELECT COALESCE(SUM(running_minutes), 0) / 60.0 FROM daily_running_hours WHERE line = %s AND date >= %s"
            cursor.execute(query_db, (line_name, start_date))
        else:
            query_db = "SELECT COALESCE(SUM(running_minutes), 0) / 60.0 FROM daily_running_hours WHERE line = %s"
            cursor.execute(query_db, (line_name,))
            
        res_db = cursor.fetchone()
        if res_db and res_db[0] is not None:
             db_hours = float(res_db[0])
             
        # 2. Hitung jam dari Excel History (Monte Carlo source)
        # Jika start_date ada, kita hanya ambil data excel yg >= start_date
        # Ini penting agar tidak double counting jika data excel overlap dengan db, 
        # TAPI asumsinya data excel adalah 'historical' dan db adalah 'real-time/ongoing'.
        # Jika user minta "sejak tanggal X", kita harus cek apakah tanggal X itu ada di masa lalu (excel) atau masa kini.
        
        excel_hours = 0.0
        # Kita import di sini untuk hindari circular import jika memungkinkan, atau pakai helper lain
        # Tapi karena utils/monte_carlo.py import database.py, kita tidak bisa import monte_carlo di sini.
        # Solusi: Baca Excel manual atau pakai pandas langsung di sini.
        
        try:
            excel_path = "RunningHours.xlsx"
            if start_date:
                # Cek file excel
                import os
                if os.path.exists(excel_path):
                    df_ex = pd.read_excel(excel_path)
                    # Mapping column lines
                    col_map = {
                        "Mesin Urea IB\nA": "Line A", "Mesin Urea IB\nB": "Line B",
                        "Mesin Urea IB\nC": "Line C", "Mesin Urea IB\nD": "Line D"
                    }
                    df_ex = df_ex.rename(columns=col_map)
                    
                    if 'Tanggal' in df_ex.columns and line_name in df_ex.columns:
                        df_ex['Tanggal'] = pd.to_datetime(df_ex['Tanggal'])
                        # Filter tanggal >= start_date
                        mask = df_ex['Tanggal'].dt.date >= start_date
                        filtered_df = df_ex.loc[mask]
                        
                        # Sum running hours (total per shift / day)
                        # Data excel biasanya per shift 8 jam? Atau akumulasi?
                        # Berdasarkan monte_carlo.py: daily_df = df.groupby('Tanggal')...sum()
                        # Kita sum kolom line tersebut
                        excel_hours = filtered_df[line_name].sum()
        except Exception as e:
            print(f"Excel read error in get_total_running_hours: {e}")

        conn.close()
        
        # Total = DB + Excel
        # Catatan: Ini asumsi DB dan Excel tidak overlap datanya. 
        # Jika DB mencatat realtime mulai hari ini, dan Excel data historis sampai kemarin, maka aman.
        return db_hours + excel_hours
        
    except Exception:
        return 0.0

def normalize_line_name(line_name):
    """
    Normalize line name to match daily_running_hours format.
    daily_running_hours uses "Line A", "Line B", etc.
    reliability_analysis might use "A", "B", "Line A", etc.
    """
    if not line_name:
        return line_name

    line_name = str(line_name).strip()

    # If already in "Line X" format, return as-is
    if line_name.startswith("Line "):
        return line_name

    # If single letter like "A", "B", "C", "D", convert to "Line A", etc.
    if len(line_name) == 1 and line_name.upper() in ['A', 'B', 'C', 'D']:
        return f"Line {line_name.upper()}"

    # Otherwise return as-is
    return line_name


def _estimate_missing_hours_monte_carlo(daily_samples, missing_day_factors, seed_key, num_simulations=500):
    """
    Estimate total missing running hours using Monte Carlo sampling.
    Only used for monitoring calculations (no DB writes).
    """
    if not missing_day_factors:
        return 0.0

    valid_samples = [float(x) for x in daily_samples if x is not None and float(x) > 0]
    if not valid_samples:
        # Final fallback if no positive historical usage is available
        return float(sum(float(x) for x in missing_day_factors if float(x) > 0)) * 8.0

    # Deterministic seed to avoid noisy value changes on every rerun.
    factors = [float(x) for x in missing_day_factors if float(x) > 0]
    if not factors:
        return 0.0

    seed_src = f"{seed_key}|{len(factors)}|{len(valid_samples)}|{','.join(f'{x:.4f}' for x in factors)}"
    seed = int(hashlib.sha256(seed_src.encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    sample_arr = np.array(valid_samples, dtype=float)
    factors_arr = np.array(factors, dtype=float)

    simulated_totals = []
    for _ in range(num_simulations):
        sampled_days = rng.choice(sample_arr, size=len(factors_arr), replace=True)
        simulated_totals.append(float(np.sum(sampled_days * factors_arr)))

    return float(np.median(simulated_totals))


def get_db_running_hours_since(line_name, start_datetime):
    """
    Get total running hours from DB AFTER the start_datetime (last failure date).
    Used to calculate accumulated hours since last failure for maintenance prediction.

    Missing dates (no row) are estimated with Monte Carlo from historical DB usage.
    Existing rows with running_hours = 0 are kept as 0 (not imputed).
    Normalizes line name to match daily_running_hours format.
    """
    try:
        if not start_datetime:
            return 0.0

        conn = get_connection()
        cursor = conn.cursor()

        # Convert to datetime + date baseline
        if isinstance(start_datetime, datetime):
            start_dt = start_datetime
            start_date = start_datetime.date()
        elif hasattr(start_datetime, 'date'):
            start_date = start_datetime.date()
            start_dt = datetime.combine(start_date, datetime.min.time())
        else:
            start_date = start_datetime
            start_dt = datetime.combine(start_date, datetime.min.time())

        # Normalize line name (e.g., "A" -> "Line A")
        normalized_line = normalize_line_name(line_name)

        end_date = datetime.now().date()
        if start_date > end_date:
            conn.close()
            return 0.0

        # 1) Fetch actual daily records in monitoring window
        query = """
            SELECT
                date,
                COALESCE(running_hours, 0) as running_hours,
                COALESCE(running_minutes, 0) as running_minutes
            FROM daily_running_hours
            WHERE line = %s AND date >= %s AND date <= %s
        """
        cursor.execute(query, (normalized_line, start_date, end_date))
        rows = cursor.fetchall()

        # Fraction of start date that should be counted (after repair/analysis time)
        start_fraction = 1.0
        if isinstance(start_dt, datetime):
            sec_of_day = (start_dt.hour * 3600) + (start_dt.minute * 60) + start_dt.second
            start_fraction = max(0.0, min(1.0, (86400.0 - sec_of_day) / 86400.0))

        db_hours = 0.0
        existing_dates = set()
        for row_date, run_hours, run_minutes in rows:
            existing_dates.add(row_date)
            h = float(run_hours) if run_hours else 0.0
            m = float(run_minutes) / 60.0 if run_minutes else 0.0
            # Keep explicit 0 as real data; fallback to minutes only if hours missing/zero but minutes > 0.
            day_hours = h if h > 0 else m
            if row_date == start_date:
                day_hours *= start_fraction
            db_hours += day_hours

        # 2) Detect missing dates (no row at all) to be imputed with Monte Carlo
        expected_dates = pd.date_range(start=start_date, end=end_date, freq="D")
        missing_dates = [d.date() for d in expected_dates if d.date() not in existing_dates]
        missing_day_factors = [start_fraction if d == start_date else 1.0 for d in missing_dates]

        # 3) Build Monte Carlo sample pool from DB AFTER start_date
        sample_pool = []
        cursor.execute(
            """
            SELECT COALESCE(running_hours, 0), COALESCE(running_minutes, 0)
            FROM daily_running_hours
            WHERE line = %s
              AND date >= %s
              AND (running_hours > 0 OR running_minutes > 0)
            """,
            (normalized_line, start_date)
        )
        line_rows = cursor.fetchall()
        for h, m in line_rows:
            hh = float(h) if h else 0.0
            mm = float(m) / 60.0 if m else 0.0
            val = hh if hh > 0 else mm
            if val > 0:
                sample_pool.append(val)

        # Fallback: use all lines AFTER start_date if this line has very limited history
        if len(sample_pool) < 10:
            cursor.execute(
                """
                SELECT COALESCE(running_hours, 0), COALESCE(running_minutes, 0)
                FROM daily_running_hours
                WHERE date >= %s
                  AND (running_hours > 0 OR running_minutes > 0)
                """
                ,
                (start_date,)
            )
            all_rows = cursor.fetchall()
            for h, m in all_rows:
                hh = float(h) if h else 0.0
                mm = float(m) / 60.0 if m else 0.0
                val = hh if hh > 0 else mm
                if val > 0:
                    sample_pool.append(val)

        conn.close()

        seed_key = f"{normalized_line}|{start_date}|{end_date}"
        missing_hours = _estimate_missing_hours_monte_carlo(sample_pool, missing_day_factors, seed_key)
        total_hours = db_hours + missing_hours

        # Debug logging
        print(f"[DEBUG] get_db_running_hours_since: line={line_name} -> {normalized_line}")
        print(f"[DEBUG]   start_date={start_date}, end_date={end_date}")
        print(f"[DEBUG]   db_days={len(existing_dates)}, db_hours={db_hours:.1f}")
        print(f"[DEBUG]   start_fraction={start_fraction:.3f}")
        print(f"[DEBUG]   missing_days={len(missing_dates)}, mc_missing_hours={missing_hours:.1f}")
        print(f"[DEBUG]   TOTAL={total_hours:.1f} hours")

        return total_hours
    except Exception as e:
        print(f"Error get_db_running_hours_since: {e}")
        return 0.0

def get_unique_values(column_name):
    """Fetch unique values for dropdowns (machine_name, line, area)."""
    try:
        query = f"SELECT DISTINCT {column_name} FROM reliability_analysis WHERE {column_name} IS NOT NULL AND {column_name} != '' ORDER BY {column_name}"
        df = execute_query_df(query)
        if not df.empty:
            return df[column_name].tolist()
        return []
    except Exception:
        return []

def check_duplicate_analysis(machine, line, area):
    """Check if analysis for this combination already exists."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        # Handle area being None or empty string
        if area:
            query = "SELECT COUNT(*) FROM reliability_analysis WHERE machine_name = %s AND line = %s AND area = %s"
            cursor.execute(query, (machine, line, area))
        else:
            query = "SELECT COUNT(*) FROM reliability_analysis WHERE machine_name = %s AND line = %s AND (area IS NULL OR area = '')"
            cursor.execute(query, (machine, line))
        
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    except Exception:
        return False

def get_machine_list():
    try:
        # Fetch all records ordered by latest first
        query = "SELECT machine_name, line, best_distribution, mtbf_hours, failure_threshold_hours, created_at FROM reliability_analysis ORDER BY created_at DESC"
        df = execute_query_df(query)
        
        if not df.empty:
            # Keep only the latest analysis for each machine and line combination
            # This allows "Mesin A" on "Line A" and "Mesin A" on "Line B" to coexist if needed
            df = df.drop_duplicates(subset=['machine_name', 'line'], keep='first')
            return df
            
        return df
    except Exception as e:
        print(f"Error get_machine_list: {e}")
        # Return empty DataFrame with EXPECTED COLUMNS
        return pd.DataFrame(columns=["machine_name", "line", "best_distribution", "mtbf_hours", "failure_threshold_hours", "created_at"])

def get_latest_analysis(machine_name, line=None):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if line:
            query = """
                SELECT * FROM reliability_analysis 
                WHERE machine_name = %s AND line = %s
                ORDER BY created_at DESC LIMIT 1
            """
            cursor.execute(query, (machine_name, line))
        else:
            query = """
                SELECT * FROM reliability_analysis 
                WHERE machine_name = %s 
                ORDER BY created_at DESC LIMIT 1
            """
            cursor.execute(query, (machine_name,))
        
        result = cursor.fetchone()
        conn.close()
        return result
    except Exception:
        return None

def get_current_shift():
    """
    Shift 1: 23:00 - 07:00 (Associated with date of 07:00)
    Shift 2: 07:00 - 15:00
    Shift 3: 15:00 - 23:00
    """
    now = datetime.now()
    hour = now.hour
    
    if 7 <= hour < 15:
        shift = 2
        date = now.date()
    elif 15 <= hour < 23:
        shift = 3
        date = now.date()
    else:
        shift = 1
        # If 23:00-23:59, it belongs to tomorrow's Shift 1 (ends tomorrow morning)
        # If 00:00-06:59, it belongs to today's Shift 1
        if hour >= 23:
            date = now.date() + timedelta(days=1)
        else:
            date = now.date()
            
    return shift, date

def update_daily_db(line_name, add_running_minute=False):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        today = datetime.now().date()
        increment = 1 if add_running_minute else 0
        
        # 1. Update Daily Running Hours (Legacy/Total)
        query_daily = """
            INSERT INTO daily_running_hours 
            (line, date, running_minutes, running_hours, total_production)
            VALUES (%s, %s, %s, %s, 1)
            ON DUPLICATE KEY UPDATE
            running_minutes = running_minutes + VALUES(running_minutes),
            running_hours = (running_minutes) / 60.0,
            total_production = total_production + 1
        """
        cursor.execute(query_daily, (line_name, today, increment, increment/60.0))
        
        # 2. Update Shift Running Hours
        shift, shift_date = get_current_shift()
        query_shift = """
            INSERT INTO shift_running_hours
            (line, date, shift, running_minutes, running_hours)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            running_minutes = running_minutes + VALUES(running_minutes),
            running_hours = (running_minutes) / 60.0
        """
        cursor.execute(query_shift, (line_name, shift_date, shift, increment, increment/60.0))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB Error: {e}")

def get_daily_history(line_name, limit=30):
    try:
        query = """
            SELECT date, line, running_hours
            FROM daily_running_hours
            WHERE line = %s
            ORDER BY date ASC LIMIT %s
        """
        df = execute_query_df(query, (line_name, int(limit)))
        return df
    except Exception as e:
        return pd.DataFrame()

def get_combined_history():
    try:
        query = """
            SELECT date, line, running_hours 
            FROM daily_running_hours 
            WHERE line IN ('Line A', 'Line B', 'Line C', 'Line D')
            ORDER BY date ASC
        """
        df = execute_query_df(query)
        
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
        return df
    except Exception as e:
        return pd.DataFrame()
    
def get_maintenance_forecast():
    """
    Mengambil data gabungan:
    1. Profil Mesin (Analysis)
    2. Total Jam Jalan (Real-time)
    3. Rata-rata pemakaian harian (Trend 30 hari terakhir)
    Untuk menghasilkan estimasi tanggal maintenance.
    """
    try:
        # Query Kompleks:
        # - Ambil analisis terakhir per mesin
        # - Hitung rata-rata jam jalan (avg_daily_usage) dari tabel daily_running_hours
        query = """
        SELECT
            ra.machine_name,
            ra.line,
            ra.mtbf_hours,
            ra.failure_threshold_hours, -- Ini adalah Critical Time (R=30%)
            ra.created_at as last_analysis_date,

            -- Subquery untuk total jam jalan saat ini (sejak analisis terakhir/mesin rusak)
            (SELECT COALESCE(SUM(running_minutes), 0) / 60.0
             FROM daily_running_hours
             WHERE line = ra.line AND date >= DATE(ra.created_at)) as total_current_hours,

            -- Subquery untuk rata-rata jam jalan 30 hari terakhir
            (SELECT AVG(running_hours)
             FROM daily_running_hours
             WHERE line = ra.line
             AND date >= DATE_SUB(NOW(), INTERVAL 30 DAY)) as avg_daily_usage

        FROM reliability_analysis ra
        WHERE ra.id IN (
            SELECT MAX(id) FROM reliability_analysis GROUP BY line
        )
        ORDER BY ra.line ASC
        """
        df = execute_query_df(query)
        return df
    except Exception as e:
        print(f"Forecast Error: {e}")
        return pd.DataFrame()

def get_daily_hours_pool_from_db(line_name=None, start_date=None, end_date=None, min_days=30):
    """
    Get daily running hours from database for Monte Carlo sampling.
    Returns a list of daily hours values that can be used for random sampling.

    Args:
        line_name: Optional line filter. If None, returns data from all lines.
        min_days: Minimum number of days of data required.

    Returns:
        List of daily running hours values for sampling.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()

        where_clause = ["(running_hours > 0 OR running_minutes > 0)"]
        params = []

        if start_date:
            where_clause.append("date >= %s")
            params.append(start_date)
        if end_date:
            where_clause.append("date <= %s")
            params.append(end_date)

        where_sql = " AND ".join(where_clause)

        if line_name:
            # Normalize line name (e.g., "A" -> "Line A")
            normalized_line = normalize_line_name(line_name)
            params = [normalized_line] + params
            query = """
                SELECT COALESCE(running_hours, 0), COALESCE(running_minutes, 0)
                FROM daily_running_hours
                WHERE line = %s AND """ + where_sql + """
                ORDER BY date DESC
            """
            cursor.execute(query, tuple(params))
        else:
            query = """
                SELECT COALESCE(running_hours, 0), COALESCE(running_minutes, 0)
                FROM daily_running_hours
                WHERE """ + where_sql + """
                ORDER BY date DESC
            """
            cursor.execute(query, tuple(params))

        rows = cursor.fetchall()
        conn.close()

        if rows:
            daily_hours = []
            for row in rows:
                h = float(row[0]) if row[0] else 0.0
                m = float(row[1]) / 60.0 if row[1] else 0.0
                val = h if h > 0 else m
                if val > 0:
                    daily_hours.append(val)
            return daily_hours

        return []

    except Exception as e:
        print(f"Error get_daily_hours_pool_from_db: {e}")
        return []

def get_daily_hours_stats_from_db(line_name, start_date=None, end_date=None):
    """
    Get statistics of daily running hours from database.

    Returns:
        Dictionary with mean, std, min, max, count of daily hours.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Normalize line name (e.g., "A" -> "Line A")
        normalized_line = normalize_line_name(line_name)

        where_clause = ["line = %s", "(running_hours > 0 OR running_minutes > 0)"]
        params = [normalized_line]
        if start_date:
            where_clause.append("date >= %s")
            params.append(start_date)
        if end_date:
            where_clause.append("date <= %s")
            params.append(end_date)

        query = """
            SELECT
                AVG(CASE WHEN running_hours > 0 THEN running_hours ELSE (running_minutes / 60.0) END) as mean_hours,
                STDDEV(CASE WHEN running_hours > 0 THEN running_hours ELSE (running_minutes / 60.0) END) as std_hours,
                MIN(CASE WHEN running_hours > 0 THEN running_hours ELSE (running_minutes / 60.0) END) as min_hours,
                MAX(CASE WHEN running_hours > 0 THEN running_hours ELSE (running_minutes / 60.0) END) as max_hours,
                COUNT(*) as data_count
            FROM daily_running_hours
            WHERE """ + " AND ".join(where_clause)
        cursor.execute(query, tuple(params))
        row = cursor.fetchone()
        conn.close()

        if row and row[0]:
            return {
                "mean": float(row[0]) if row[0] else 0,
                "std": float(row[1]) if row[1] else 0,
                "min": float(row[2]) if row[2] else 0,
                "max": float(row[3]) if row[3] else 0,
                "count": int(row[4]) if row[4] else 0
            }

        return {"mean": 0, "std": 0, "min": 0, "max": 0, "count": 0}

    except Exception as e:
        print(f"Error get_daily_hours_stats_from_db: {e}")
        return {"mean": 0, "std": 0, "min": 0, "max": 0, "count": 0}


def debug_daily_running_hours(line_name=None):
    """
    Debug function to check what data exists in daily_running_hours table.
    Returns info about available data for troubleshooting.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Check all unique lines
        cursor.execute("SELECT DISTINCT line FROM daily_running_hours")
        lines = [row[0] for row in cursor.fetchall()]

        # Check date range and data count per line
        query = """
            SELECT
                line,
                MIN(date) as min_date,
                MAX(date) as max_date,
                COUNT(*) as record_count,
                SUM(running_hours) as total_hours,
                SUM(running_minutes) as total_minutes
            FROM daily_running_hours
            GROUP BY line
        """
        cursor.execute(query)
        rows = cursor.fetchall()

        conn.close()

        result = {
            "available_lines": lines,
            "data_per_line": []
        }

        for row in rows:
            result["data_per_line"].append({
                "line": row[0],
                "min_date": str(row[1]),
                "max_date": str(row[2]),
                "record_count": row[3],
                "total_hours": float(row[4]) if row[4] else 0,
                "total_minutes": float(row[5]) if row[5] else 0
            })

        return result

    except Exception as e:
        print(f"Error debug_daily_running_hours: {e}")
        return {"error": str(e)}
