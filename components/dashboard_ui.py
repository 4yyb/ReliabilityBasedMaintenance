import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import math
import numpy as np
import base64
import os
from datetime import datetime, timedelta
from utils.database import (
    update_daily_db, get_total_running_hours, get_machine_list, 
    get_latest_analysis, get_combined_history, get_maintenance_forecast,
    get_db_running_hours_since
)
from utils.monte_carlo import get_maintenance_schedule_monte_carlo
from services.mqtt_service import start_mqtt_client
from components import style

def get_img_as_base64(file_path):
    try:
        if os.path.exists(file_path):
            with open(file_path, "rb") as f:
                data = f.read()
            return base64.b64encode(data).decode()
    except Exception:
        pass
    return ""

def show():
    # Load Custom CSS
    style.load_css()
    
    # Load Logos
    logo1_path = "assets/logo/Danantara (1).png"
    logo2_path = "assets/logo/Logo Dep Pergudangan & Pengantongan (1).png"
    logo3_path = "assets/logo/logo-pg (1).jpeg"
    
    img1 = get_img_as_base64(logo1_path)
    img2 = get_img_as_base64(logo2_path)
    img3 = get_img_as_base64(logo3_path)
    
    # --- HEADER ---
    st.markdown(f"""
        <div class="custom-header">
            <div class="logo-container">
                <div class="logo-box" style="background: white; padding: 5px;">
                    <img src="data:image/png;base64,{img1}" style="width: 100%; height: 100%; object-fit: contain;">
                </div>
                <div class="logo-box" style="background: white; padding: 5px;">
                    <img src="data:image/png;base64,{img2}" style="width: 100%; height: 100%; object-fit: contain;">
                </div>
                <div class="logo-box" style="background: white; padding: 5px;">
                    <img src="data:image/jpeg;base64,{img3}" style="width: 100%; height: 100%; object-fit: contain;">
                </div>
            </div>
            <div class="header-text">
                <h1>Machine Reliability Dashboard</h1>
                <p>Real-time Monitoring & Predictive Maintenance System</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # MQTT Status
    # UI client only for live display; DB writes are handled by collector.py
    mqtt_state = start_mqtt_client(write_to_db=False)
    
    # --- KPI CARDS (LINES) ---
    st.markdown("### Line Status Overview")
    
    lines = ["Line A", "Line B", "Line C", "Line D"]
    cols = st.columns(4)
    
    mtbf_data = {} # Store for charts

    # Pre-process machine data once
    df_machines = get_machine_list()
    
    # Debug: Print machines found
    if df_machines.empty:
        st.sidebar.warning("Tidak ada data mesin ditemukan di database.")
    
    if not df_machines.empty and 'line' in df_machines.columns:
        # Normalize line names for comparison (strip whitespace, lowercase)
        # Handle potential None values in 'line' column
        df_machines['line'] = df_machines['line'].fillna('')
        df_machines['line_normalized'] = df_machines['line'].astype(str).str.strip().str.lower()
    
    for i, line in enumerate(lines):
        with cols[i]:
            # Filter machines for this specific line
            machine_options = ["-"]
            if not df_machines.empty and 'line' in df_machines.columns:
                target_line = line.strip().lower()
                # Use normalized column
                filtered_machines = df_machines[df_machines['line_normalized'] == target_line]
                
                if not filtered_machines.empty:
                    machine_options = ["-"] + filtered_machines['machine_name'].tolist()

            # Get Data
            mqtt_key = line
            val = mqtt_state.data.get(mqtt_key, {}).get('value', 0.0)
            
            # Determine Status
            if val >= 45.0:
                status_label = "Running"
                status_color = "normal" # Greenish in Streamlit default
            elif val <= 2.0:
                status_label = "Idle"
                status_color = "off" # Gray
            else:
                status_label = "Filling"
                status_color = "off"

            # RUL Calculation
            # Removed dropdown as per user request (moved to Reliability Curve tab)
            
            # We use a container to mimic a card
            with st.container():
                st.metric(
                    label=f"📦 {line} Weight",
                    value=f"{val:.1f} Kg",
                    delta=status_label,
                    delta_color=status_color
                )

    st.markdown("---")

    # --- MAIN CONTENT GRID ---
    col_main, col_side = st.columns([2, 1])

    # Live Update always enabled at 0.2s

    # LEFT: CHARTS
    with col_main:
        # st.subheader("Analytics & Trends") # Removed to prevent double header issue
        tf = st.selectbox("Timeframe", ["Weekly", "Monthly", "Year", "Lifetime"], key="tf_main")
        tab1, tab2, tab3 = st.tabs(["Running Hours", "Reliability Curve (RUL)", "Jadwal Perawatan"])
        
        df_chart = get_combined_history()
        colors = {
            "Line A": "#007bff", 
            "Line B": "#dc3545",
            "Line C": "#28a745", 
            "Line D": "#ffc107"
        } 
        if not df_chart.empty:
            df_chart['date'] = pd.to_datetime(df_chart['date'])
            if tf != "Lifetime":
                days_map = {"Weekly": 7, "Monthly": 30, "Year": 365}
                start = pd.Timestamp.now() - pd.Timedelta(days=days_map[tf])
                df_chart = df_chart[df_chart['date'] >= start]
            df_chart = df_chart.sort_values(by=['line', 'date'])
            df_chart['cumulative_hours'] = df_chart.groupby('line')['running_hours'].cumsum()

        # 1. Production / Cumulative
        with tab1:
            if not df_chart.empty:
                # User requested "Daily" chart running hours (Variation view), NOT cumulative.
                # Use 'running_hours' (daily increments) instead of 'cumulative_hours'.
                
                fig = px.line(
                    df_chart, x="date", y="running_hours", color="line", 
                    color_discrete_map=colors, markers=True
                )
                fig.update_layout(
                    title="Running Hours (Variation)",
                    xaxis_title="Date",
                    yaxis_title="Hours / Day",
                    legend_title="Line",
                    plot_bgcolor="white",
                    hovermode="x unified"
                )
                fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#f0f0f0')
                fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#f0f0f0')
                # Enforce visible range change according to filtered data
                try:
                    x_min = df_chart['date'].min()
                    x_max = df_chart['date'].max()
                    fig.update_xaxes(range=[x_min, x_max])
                except Exception:
                    pass
                st.plotly_chart(fig, width="stretch")
            else:
                st.info("No historical data available yet.")

        # Reliability Curve
        with tab2:
            st.subheader("Reliability Curve Analysis")
            
            if not df_machines.empty:
                # Ensure we have the necessary columns
                if 'machine_name' in df_machines.columns and 'line' in df_machines.columns:
                     # Create labels for unique identification
                     machine_labels = [f"{row['machine_name']} ({row['line']})" for _, row in df_machines.iterrows()]
                     
                     # Select Box for dedicated analysis view
                     sel_label = st.selectbox("Pilih Mesin untuk Analisis:", machine_labels, key="rc_machine_select")
                     
                     if sel_label:
                         # Find the row that matches the label
                         sel_index = machine_labels.index(sel_label)
                         sel_row = df_machines.iloc[sel_index]
                         
                         m_name = sel_row['machine_name']
                         m_line = sel_row['line']
                         
                         # Fetch Analysis
                         ana = get_latest_analysis(m_name, m_line)
                         
                         if ana:
                             # Display Key Metrics
                             c1, c2, c3 = st.columns(3)
                             dist = ana.get('best_distribution', 'Unknown')
                             mtbf = float(ana.get('mtbf_hours', 0) or 0)
                             crit_time = float(ana.get('failure_threshold_hours', 0) or mtbf)
                             
                             c1.metric("Distribution", dist)
                             c2.metric("Critical Time (R=30%)", f"{crit_time:.1f} Hours")
                             
                             # Get Current Running Hours (Line Total)
                             # Start counting from the last analysis/failure date
                             analysis_date = ana.get('created_at')
                             if isinstance(analysis_date, str):
                                 try:
                                     analysis_date = datetime.strptime(analysis_date, "%Y-%m-%d %H:%M:%S")
                                 except:
                                     pass
                             
                             # Base hours from analysis snapshot (Calculated by R from Excel)
                             base_hours = float(ana.get('current_running_hours', 0) or 0)
                             
                             # Additional hours from DB since analysis was created
                             added_hours = get_db_running_hours_since(m_line, analysis_date)
                             
                             curr_hours = base_hours + added_hours
                             
                             # --- Reliability Function Logic ---
                             def get_reliability(t, params):
                                 try:
                                     if t < 0: return 1.0
                                     d_type = params.get('best_distribution')
                                     
                                     if d_type == 'weibull':
                                         beta = float(params.get('weibull_beta') or 0)
                                         eta = float(params.get('weibull_eta') or 0)
                                         if eta > 0:
                                             return math.exp(-((t/eta)**beta))
                                     
                                     elif d_type == 'exponential':
                                         rate = float(params.get('exponential_rate') or 0)
                                         return math.exp(-rate * t)
                                         
                                     elif d_type == 'normal':
                                         mu = float(params.get('normal_mean') or 0)
                                         sigma = float(params.get('normal_sd') or 0)
                                         if sigma > 0:
                                              z = (t - mu) / (sigma * math.sqrt(2))
                                              return 0.5 * math.erfc(z)
                                              
                                     elif d_type == 'lognormal':
                                         mu_log = float(params.get('lognormal_meanlog') or 0)
                                         sd_log = float(params.get('lognormal_sdlog') or 0)
                                         if t > 0 and sd_log > 0:
                                              z = (math.log(t) - mu_log) / (sd_log * math.sqrt(2))
                                              return 0.5 * math.erfc(z)
                                         elif t <= 0: return 1.0
                                         
                                 except Exception:
                                     return None
                                 return None
                             # ----------------------------------

                             # Generate Curve Points
                             # Plot from 0 to 1.5x critical time or current hours (whichever is larger)
                             max_x = max(curr_hours * 1.2, crit_time * 1.5, 100)
                             x_vals = np.linspace(0, max_x, 200)
                             y_vals = [get_reliability(x, ana) for x in x_vals]
                             
                             # Fallback if calculation fails (e.g. missing params)
                             if any(y is None for y in y_vals):
                                 lam = 1.20397 / crit_time if crit_time > 0 else 0
                                 y_vals = [math.exp(-lam * x) if crit_time > 0 else 0 for x in x_vals]
                                 st.caption("⚠️ Using approximation curve (exact distribution parameters missing)")

                             # Create Plotly Figure
                             fig = go.Figure()
                             
                             # 1. Main Curve
                             fig.add_trace(go.Scatter(
                                 x=x_vals, 
                                 y=y_vals, 
                                 mode='lines', 
                                 name='Reliability Curve', 
                                 line=dict(color='blue', width=3)
                             ))
                             
                             # 2. Critical Threshold Line
                             fig.add_hline(y=0.3, line_dash="dash", line_color="red", annotation_text="Critical (30%)")
                             
                             # 3. Current Position Marker
                             curr_rel = get_reliability(curr_hours, ana)
                             if curr_rel is None: 
                                 # Fallback calculation
                                 lam = 1.20397 / crit_time if crit_time > 0 else 0
                                 curr_rel = math.exp(-lam * curr_hours) if crit_time > 0 else 0
                                 
                             fig.add_trace(go.Scatter(
                                 x=[curr_hours], 
                                 y=[curr_rel], 
                                 mode='markers+text', 
                                 name='Current Status',
                                 marker=dict(color='red', size=12, symbol='x'),
                                 text=[f"Current: {curr_hours:.1f}h (R={curr_rel:.1%})"],
                                 textposition="top right"
                             ))
                             
                             # Layout Formatting
                             fig.update_layout(
                                 title=f"Reliability vs Running Hours ({m_name})",
                                 xaxis_title="Running Hours (Cumulative)",
                                 yaxis_title="Reliability Probability",
                                 yaxis_range=[0, 1.1],
                                 hovermode="x unified",
                                 plot_bgcolor="#fff5f5"
                             )
                             
                             st.plotly_chart(fig, width="stretch", key="chart_reliability_curve")
                            
                             # Remaining Life Calculation
                             rul = crit_time - curr_hours
                             c3.metric("Est. Remaining Life", f"{rul:.1f} Hours", delta=f"{rul:.1f}h", delta_color="normal" if rul > 0 else "inverse")
                             
                         else:
                             st.warning(f"Data analisis belum tersedia untuk {m_name} ({m_line}). Silakan lakukan analisis baru.")
                else:
                    st.error("Format data mesin tidak valid (Missing columns).")
            else:
                st.info("Belum ada data mesin di database. Silakan input analisis baru.")

        # Jadwal Perawatan (Monte Carlo)
        with tab3:
            st.markdown("### Jadwal Perawatan (Prediksi Monte Carlo)")
            st.caption("Prediksi tanggal mencapai Reliability 30% (Critical Time) berdasarkan simulasi histori penggunaan dari Excel.")
            
            df_mc = get_maintenance_schedule_monte_carlo()
            if not df_mc.empty:
                # Add Life Used Percentage for Progress Bar
                # Use updated column names from monte_carlo.py
                df_mc['Life Used'] = df_mc.apply(
                    lambda x: min(float(x['Current Run (Hrs)']) / float(x['Critical Limit (Hrs)']), 1.0) if float(x['Critical Limit (Hrs)']) > 0 else 0, 
                    axis=1
                )

                # Styling Logic
                def highlight_status(val):
                    if val == 'SAFE': color = 'green'
                    elif val == 'WARNING': color = '#FFD700' # Gold
                    elif val == 'ALERT': color = 'orange'
                    elif val == 'CRITICAL': color = 'red'
                    else: color = 'black'
                    return f'color: {color}; font-weight: bold'

                # Display with Column Config
                st.dataframe(
                    df_mc.style.map(highlight_status, subset=['Status']),
                    column_config={
                        "Life Used": st.column_config.ProgressColumn(
                            "Life Used",
                            help="Current Hours vs Critical Limit",
                            format="%.2f",
                            min_value=0,
                            max_value=1,
                        ),
                        "Predicted Date": st.column_config.DateColumn(
                            "Est. Date",
                            format="DD MMM YYYY"
                        ),
                        "Color": None # Hide the color code column
                    },
                    width="stretch", # Replaced use_container_width=True
                    hide_index=True
                )
                
                # Legend
                st.markdown("""
                <div style="display:flex; gap:15px; font-size:0.8em; margin-top:10px;">
                    <span style="color:green">● > 30 Days (SAFE)</span>
                    <span style="color:#FFD700">● 14-30 Days (WARNING)</span>
                    <span style="color:orange">● 7-14 Days (ALERT)</span>
                    <span style="color:red">● < 7 Days (CRITICAL)</span>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("Belum ada data analisis atau histori penggunaan yang cukup untuk prediksi.")

    # RIGHT: SCHEDULE
    with col_side:
        st.subheader("Maintenance Forecast")
        
        # Use Monte Carlo for sidebar too for consistency
        df_mc_side = get_maintenance_schedule_monte_carlo()
        
        if not df_mc_side.empty:
            # Process forecast
            schedule_list = []
            for _, row in df_mc_side.iterrows():
                days_rem = row['Est. Days Left']
                if days_rem is None: continue 
                
                # Priority Logic based on Days
                if days_rem <= 7:
                    priority = 1 # CRITICAL
                    status_icon = "🔴"
                    card_border = "2px solid red"
                elif days_rem <= 14:
                    priority = 2 # ALERT
                    status_icon = "🟠"
                    card_border = "2px solid orange"
                elif days_rem <= 30:
                    priority = 3 # WARNING
                    status_icon = "🟡"
                    card_border = "1px solid #FFD700"
                else:
                    priority = 4 # SAFE
                    status_icon = "🟢"
                    card_border = "1px solid #ddd"
                
                schedule_list.append({
                    "line": row['Line'],
                    "days": int(days_rem),
                    "icon": status_icon,
                    "machine": row['Machine'],
                    "prio": priority,
                    "border": card_border,
                    "status_text": row['Status']
                })
            
            # Sort by Priority (Critical first)
            schedule_list.sort(key=lambda x: x['prio'])
            
            # Render as Custom Cards
            for item in schedule_list:
                with st.container():
                    st.markdown(
                        f"""
                        <div style="border:{item['border']}; padding:10px; border-radius:8px; margin-bottom:10px; background-color:white;">
                            <div style="display:flex; justify-content:space-between;">
                                <strong>{item['icon']} {item['line']}</strong>
                                <span style="color:#888; font-size:0.9em">{item['machine']}</span>
                            </div>
                            <div style="margin-top:5px; font-size:1.2em; font-weight:bold;">
                                {item['days']} Days Left
                            </div>
                            <div style="font-size:0.8em; color:#666; display:flex; justify-content:space-between;">
                                <span>Est: {(datetime.now() + timedelta(days=item['days'])).strftime('%d %b')}</span>
                                <span style="font-weight:bold">{item['status_text']}</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True
                    )
        else:
            st.info("No maintenance data available.")
            st.markdown("Use **Analysis Input** to add machine data.")
