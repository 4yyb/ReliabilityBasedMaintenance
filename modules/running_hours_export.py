from io import BytesIO
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from components import style
from utils.database import get_connection


SHIFT_ROMAN = {
    1: "I",
    2: "II",
    3: "III",
}

LINE_TEMPLATE_COL = {
    "Line A": "Mesin Urea IB\nA",
    "Line B": "Mesin Urea IB\nB",
    "Line C": "Mesin Urea IB\nC",
    "Line D": "Mesin Urea IB\nD",
}


def _fetch_shift_data(start_date, end_date):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT
            date,
            shift,
            line,
            COALESCE(running_hours, 0) AS running_hours,
            COALESCE(running_minutes, 0) AS running_minutes
        FROM shift_running_hours
        WHERE date BETWEEN %s AND %s
          AND shift IN (1, 2, 3)
        ORDER BY date ASC, shift ASC, line ASC
    """
    cursor.execute(query, (start_date, end_date))
    rows = cursor.fetchall()
    conn.close()

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df["Tanggal"] = pd.to_datetime(df["date"]).dt.date
    df["ShiftNum"] = df["shift"].astype(int)
    df["Line"] = df["line"].astype(str)
    df["Running Hours"] = df.apply(
        lambda x: float(x["running_hours"]) if float(x["running_hours"] or 0) > 0 else float(x["running_minutes"] or 0) / 60.0,
        axis=1,
    )
    return df[["Tanggal", "ShiftNum", "Line", "Running Hours"]]


def _to_runninghours_template(df, start_date, end_date):
    if df.empty:
        base = pd.DataFrame(columns=["Tanggal", "Shift"] + list(LINE_TEMPLATE_COL.values()))
        return base

    temp = df.copy()
    temp["Shift"] = temp["ShiftNum"].map(SHIFT_ROMAN).fillna(temp["ShiftNum"].astype(str))
    temp["TemplateLine"] = temp["Line"].map(LINE_TEMPLATE_COL)
    temp = temp.dropna(subset=["TemplateLine"])

    pv = temp.pivot_table(
        index=["Tanggal", "Shift"],
        columns="TemplateLine",
        values="Running Hours",
        aggfunc="sum",
        fill_value=0.0,
    ).reset_index()

    # Ensure complete date x shift combinations exist (same pattern as RunningHours.xlsx)
    all_dates = pd.date_range(start=start_date, end=end_date, freq="D").date
    all_shifts = ["I", "II", "III"]
    full_idx = pd.MultiIndex.from_product([all_dates, all_shifts], names=["Tanggal", "Shift"])
    pv = pv.set_index(["Tanggal", "Shift"]).reindex(full_idx, fill_value=0.0).reset_index()

    for col in LINE_TEMPLATE_COL.values():
        if col not in pv.columns:
            pv[col] = 0.0

    pv = pv[["Tanggal", "Shift"] + list(LINE_TEMPLATE_COL.values())]
    pv = pv.sort_values(["Tanggal", "Shift"], ascending=[True, True])
    return pv


def _to_excel_bytes(df, sheet_name="RunningHours"):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
    output.seek(0)
    return output.getvalue()


def show():
    style.load_css()
    st.header("Export Running Hours")
    st.caption("Unduh data running hours dari database dalam format mirip RunningHours.xlsx.")

    today = datetime.now().date()
    default_start = today - timedelta(days=7)

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Tanggal Mulai", value=default_start)
    with col2:
        end_date = st.date_input("Tanggal Akhir", value=today)

    if start_date > end_date:
        st.error("Tanggal mulai tidak boleh lebih besar dari tanggal akhir.")
        return

    if st.button("Ambil Data & Siapkan Excel", type="primary"):
        df_raw = _fetch_shift_data(start_date, end_date)
        if df_raw.empty:
            st.warning("Tidak ada data running hours pada rentang tanggal tersebut.")
            return

        export_df = _to_runninghours_template(df_raw, start_date, end_date)
        sheet = "RunningHours"
        file_name = f"running_hours_template_{start_date}_{end_date}.xlsx"

        st.success(f"Data siap diunduh ({len(export_df)} baris).")
        st.dataframe(export_df.head(50), width="stretch", hide_index=True)

        excel_data = _to_excel_bytes(export_df, sheet_name=sheet)
        st.download_button(
            label="Download Excel",
            data=excel_data,
            file_name=file_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"download_running_hours_{start_date}_{end_date}_{sheet}",
        )
