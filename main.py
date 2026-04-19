import streamlit as st

# 1. Config Halaman (Hanya boleh ada di main.py, HARUS di awal)
st.set_page_config(
    page_title="Production Reliability System",
    layout="wide"
)

# Import modul-modul SETELAH set_page_config
from components import dashboard_ui
from modules import analysis, history, guidelines, running_hours_export

# 2. Initialize session state
if 'active_page' not in st.session_state:
    st.session_state.active_page = "Dashboard Monitoring"
elif st.session_state.active_page == "Guidelines":
    st.session_state.active_page = "Tutorial"
elif st.session_state.active_page == "Panduan":
    st.session_state.active_page = "Tutorial"
# Roboflow-inspired layout (sidebar-first, compact cards, clean hierarchy)
st.markdown(
    """
    <style>
    :root {
        --brand-50: #f1f8f3;
        --brand-500: #4CAF50;
        --brand-600: #3f9644;
        --ink-900: #101828;
        --ink-700: #344054;
        --ink-500: #667085;
        --line-200: #e4e7ec;
        --surface: #ffffff;
        --surface-alt: #f8fafc;
        --sidebar-width: 280px;
    }
    [data-testid="stAppViewContainer"] {
        background: var(--surface-alt);
    }
    [data-testid="stSidebar"] {
        width: var(--sidebar-width) !important;
        min-width: var(--sidebar-width) !important;
        max-width: var(--sidebar-width) !important;
        border-right: 1px solid var(--line-200) !important;
        background: var(--surface) !important;
    }
    [data-testid="stAppViewContainer"] .block-container {
        max-width: 1400px !important;
        width: 100% !important;
        padding-top: 1.4rem !important;
        padding-bottom: 1.6rem !important;
        padding-left: 1.8rem !important;
        padding-right: 1.8rem !important;
        box-sizing: border-box;
    }
    [data-testid="stSidebar"] .block-container {
        padding-top: 1.1rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        padding-bottom: 0.8rem !important;
    }
    [data-testid="stSidebar"] button {
        width: 100%;
        height: 44px;
        border-radius: 10px;
        border: 1px solid var(--line-200);
        background: var(--surface);
        color: var(--ink-700);
        font-weight: 600;
        text-align: left;
        padding-left: 0.8rem;
        transition: all 0.16s ease;
    }
    [data-testid="stSidebar"] button:hover {
        border-color: #c7ddc8;
        background: var(--brand-50);
        color: #1f6f2a;
    }
    [data-testid="stSidebar"] button[kind="primary"] {
        background: var(--brand-500) !important;
        color: #fff !important;
        border-color: var(--brand-500) !important;
        box-shadow: 0 1px 2px rgba(16, 24, 40, 0.12);
    }
    /* Hide Streamlit default sidebar collapse button */
    [data-testid="stSidebarCollapseButton"],
    button[title="Collapse sidebar"],
    button[title="Expand sidebar"] {
        display: none !important;
    }
    /* Hide top-right Streamlit toolbar */
    header[data-testid="stHeader"] {
        display: none !important;
    }
    [data-testid="stToolbar"] {
        display: none !important;
    }
    [data-testid="stSidebar"] .stCaption {
        color: var(--ink-500) !important;
    }
    [data-testid="stSidebar"] .stDivider {
        margin-top: 0.7rem !important;
        margin-bottom: 0.7rem !important;
    }
    .menu-title {
        font-weight: 800;
        line-height: 1.2;
        letter-spacing: 0.2px;
        margin: 0.2rem 0 0.3rem 0;
    }
    .menu-title .tiny {
        font-size: 0.72rem;
        color: var(--ink-500);
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        display: block;
        margin-bottom: 0.2rem;
    }
    .menu-title .name {
        color: var(--ink-900);
        font-size: 1.15rem;
        display: block;
    }
    .menu-subtitle {
        color: var(--ink-500);
        font-size: 0.82rem;
        margin-bottom: 0.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# 3. Sidebar Navigasi dengan tombol
st.sidebar.markdown(
    """
    <div class="menu-title">
        <span class="tiny">Machine Reliability</span>
    </div>
    <div class="menu-subtitle">Monitoring dan analisis machine reliability</div>
    """,
    unsafe_allow_html=True
)
st.sidebar.caption("Pilih modul:")

page_options = [
    "📊  Dashboard Monitoring",
    "🧪  Input Analisis Baru",
    "🗂️  Riwayat Database",
    "📥  Export Running Hours",
    "📘  Tutorial",
]

page_map = {
    "📊  Dashboard Monitoring": "Dashboard Monitoring",
    "🧪  Input Analisis Baru": "Input Analisis Baru",
    "🗂️  Riwayat Database": "Riwayat Database",
    "📥  Export Running Hours": "Export Running Hours",
    "📘  Tutorial": "Tutorial",
}

# Render tombol menu (tanpa dropdown)
for page_label in page_options:
    page_name = page_map[page_label]
    is_active = st.session_state.active_page == page_name
    if st.sidebar.button(
        page_label,
        key=f"menu_{page_name}",
        use_container_width=True,
        type="primary" if is_active else "secondary"
    ):
        st.session_state.active_page = page_name

st.sidebar.divider()

# 4. Handle page change - clear session state
if 'previous_page' not in st.session_state:
    st.session_state.previous_page = st.session_state.active_page

if st.session_state.previous_page != st.session_state.active_page:
    # Bersihkan state analisis jika pindah dari halaman analisis
    if st.session_state.previous_page == "Input Analisis Baru":
        for key in list(st.session_state.keys()):
            if key.startswith('analysis_'):
                del st.session_state[key]

    st.session_state.previous_page = st.session_state.active_page

# 5. RENDER HALAMAN - gunakan container untuk isolasi
main_container = st.container()

with main_container:
    if st.session_state.active_page == "Dashboard Monitoring":
        dashboard_ui.show()

    elif st.session_state.active_page == "Input Analisis Baru":
        analysis.show()

    elif st.session_state.active_page == "Riwayat Database":
        history.show()

    elif st.session_state.active_page == "Export Running Hours":
        running_hours_export.show()

    elif st.session_state.active_page == "Tutorial":
        guidelines.show()
