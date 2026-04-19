import streamlit as st
import pandas as pd
from utils.database import get_connection, delete_reliability_analysis_by_ids
from components import style

def show():
    style.load_css()
    st.header("Riwayat & Database Analisis")
    
    try:
        conn = get_connection()
        
        # Query mengambil data penting saja
        query = """
            SELECT 
                id, created_at as 'Tanggal Analisis', 
                machine_name as 'Nama Mesin', 
                line as 'Lokasi Line', 
                best_distribution as 'Distribusi', 
                mtbf_hours as 'MTBF (Jam)',
                mttr_hours as 'MTTR (Jam)',
                mttf_hours as 'MTTF (Jam)',
                status
            FROM reliability_analysis
            ORDER BY created_at DESC
        """
        # Manual fetch to avoid SQLAlchemy warning with pandas read_sql
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query)
        rows = cursor.fetchall()
        df = pd.DataFrame(rows)
        
        conn.close()
        
        display_df = df.copy()
        if not display_df.empty:
            display_df.insert(0, "No", range(1, len(display_df) + 1))

        # Tampilkan nomor urut berdasarkan urutan tabel web, bukan ID database.
        st.dataframe(
            display_df.drop(columns=["id"], errors="ignore"),
            hide_index=True,
            width="stretch"
        )

        st.caption("Data ini digunakan sebagai referensi perhitungan RUL di Dashboard.")

        if not display_df.empty and "id" in display_df.columns:
            st.markdown("### Hapus Data Analisis")
            st.warning("Data yang dihapus tidak bisa dikembalikan.")

            no_options = display_df["No"].tolist()
            no_to_id = {int(row["No"]): int(row["id"]) for _, row in display_df.iterrows()}

            def format_analysis_option(row_no):
                row = display_df[display_df["No"] == row_no].iloc[0]
                tanggal = str(row.get("Tanggal Analisis", ""))[:19]
                mesin = row.get("Nama Mesin", "-")
                line = row.get("Lokasi Line", "-")
                return f"No {row_no} | {mesin} | {line} | {tanggal}"

            selected_nos = st.multiselect(
                "Pilih data analisis yang ingin dihapus:",
                options=no_options,
                format_func=format_analysis_option,
                key="history_delete_nos"
            )
            confirm_delete = st.checkbox("Saya yakin ingin menghapus data terpilih.", key="confirm_delete_analysis")

            if st.button("Hapus Data Terpilih", type="primary", key="delete_selected_analysis"):
                if not selected_nos:
                    st.error("Pilih minimal 1 data untuk dihapus.")
                elif not confirm_delete:
                    st.error("Centang konfirmasi 'Saya yakin' terlebih dahulu.")
                else:
                    selected_ids = [no_to_id[x] for x in selected_nos if x in no_to_id]
                    deleted = delete_reliability_analysis_by_ids(selected_ids)
                    if deleted > 0:
                        st.success(f"Berhasil menghapus {deleted} data analisis.")
                        st.rerun()
                    else:
                        st.error("Gagal menghapus data analisis.")
        
    except Exception as e:
        st.error(f"Gagal mengambil data: {e}")
