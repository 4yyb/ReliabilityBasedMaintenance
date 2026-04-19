import os
import streamlit as st


TUTORIAL_SECTIONS = [
    {
        "title": "1. Tampilan Dashboard (Termasuk Kondisi Mesin)",
        "objective": "Memahami tampilan utama untuk memantau kondisi mesin setiap shift.",
        "steps": [
            "Buka Dashboard Monitoring.",
            "Periksa semua line (A, B, C, D) apakah menampilkan nilai dan status mesin.",
            "Lihat grafik Running Hours untuk memantau aktivitas harian mesin.",
            "Lihat panel Maintenance Forecast untuk mengetahui mesin yang harus diprioritaskan.",
        ],
        "notes": [
            "Merah: paling mendesak, harus segera ditindak.",
            "Oranye/Kuning: perlu dijadwalkan dalam waktu dekat.",
            "Hijau: kondisi masih aman, tetap dipantau.",
        ],
        "image_path": "assets/guidelines/Dashboard Monitoring.png",
    },
    {
        "title": "2. Reliability Curve",
        "objective": "Membaca posisi kondisi mesin saat ini pada kurva reliability.",
        "steps": [
            "Masuk ke tab Reliability Curve (RUL) pada dashboard.",
            "Pilih mesin yang ingin dicek.",
            "Perhatikan titik posisi mesin saat ini pada kurva.",
            "Lihat estimasi sisa umur mesin sebagai acuan tindakan.",
        ],
        "notes": [
            "Semakin dekat ke batas kritis, semakin tinggi prioritas maintenance.",
        ],
        "image_path": "assets/guidelines/Reliability Value Chart.png",
    },
    {
        "title": "3. Tambah Data Analisis",
        "objective": "Menginput analisis mesin baru sampai data siap disimpan.",
        "steps": [
            "Masuk ke menu Input Analisis Baru.",
            "Isi/pilih nama mesin, line, dan area.",
            "Upload file Excel lalu klik Mulai Analisis.",
            "Setelah proses selesai, hasil analisis akan tampil dan tombol Simpan Analisis ke Database akan muncul.",
            "Klik Simpan Analisis ke Database jika data sudah benar.",
        ],
        "notes": [
            "Foto awal analisis dan foto setelah analisis adalah satu alur yang sama.",
            "Perbedaannya: tombol simpan baru muncul setelah analisis selesai.",
        ],
        "template_file": "kerusakanTruckloader.xlsx",
        "image_path": "assets/guidelines/Saving Reliability Analysis.png",
    },
    {
        "title": "4. Riwayat Data",
        "objective": "Melihat data analisis yang sudah pernah disimpan.",
        "steps": [
            "Masuk ke menu Riwayat Database.",
            "Cari data mesin berdasarkan nama mesin dan line.",
            "Jika ada data salah input, pilih data tersebut lalu hapus.",
            "Input ulang jika perlu agar data tetap rapi.",
        ],
        "image_path": "assets/guidelines/Hapus Data Analisis.png",
    },
    {
        "title": "5. Penanganan Masalah",
        "objective": "Panduan cepat saat tampilan tidak normal.",
        "steps": [
            "Jika angka line tidak berubah lama, refresh halaman sekali.",
            "Jika masih sama, lapor ke PIC maintenance/IT.",
            "Jika grafik kosong, catat line mana yang bermasalah lalu laporkan.",
            "Jika gagal upload data analisis, cek ulang file Excel lalu coba lagi.",
            "Jika tetap gagal, minta bantuan admin sistem.",
        ],
        "notes": [
            "Jangan menghapus data jika belum yakin, konfirmasi dulu ke supervisor.",
            "Utamakan keselamatan kerja sebelum melakukan tindakan maintenance.",
        ],
    },
]


def _show_image(image_path):
    if image_path and os.path.exists(image_path):
        st.image(image_path, use_container_width=True)
    elif image_path:
        st.info(f"Gambar belum tersedia: `{image_path}`")


def show():
    st.title("Tutorial")
    st.caption("Panduan singkat untuk operator mesin saat menjalankan monitoring harian.")

    st.info(
        "Urutan penggunaan: Dashboard Monitoring -> Reliability Curve -> Tambah Data Analisis -> "
        "Riwayat Data -> Penanganan Masalah."
    )

    for section in TUTORIAL_SECTIONS:
        with st.expander(section["title"], expanded=False):
            objective = section.get("objective")
            if objective:
                st.markdown(f"**Tujuan:** {objective}")

            steps = section.get("steps", [])
            for idx, text in enumerate(steps, start=1):
                st.markdown(f"{idx}. {text}")

            notes = section.get("notes", [])
            if notes:
                st.markdown("**Catatan penting:**")
                for note in notes:
                    st.markdown(f"- {note}")

            template_file = section.get("template_file")
            if template_file:
                if os.path.exists(template_file):
                    with open(template_file, "rb") as f:
                        st.download_button(
                            label="Download Template Excel",
                            data=f.read(),
                            file_name="Template_Kerusakan_Mesin.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            key=f"download_template_{section['title']}"
                        )
                else:
                    st.warning(f"Template tidak ditemukan: `{template_file}`")

            _show_image(section.get("image_path"))
