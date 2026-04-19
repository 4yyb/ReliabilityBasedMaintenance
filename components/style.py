import streamlit as st

def load_css():
    st.markdown("""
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
        }
        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 1.4rem;
        }
        h1, h2, h3 {
            font-family: "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            font-weight: 700;
            color: var(--ink-900);
            letter-spacing: 0.1px;
        }
        p, label {
            color: var(--ink-700);
        }

        /* Metric cards */
        div[data-testid="stMetric"] {
            background: var(--surface);
            border: 1px solid var(--line-200);
            padding: 14px;
            border-radius: 12px;
            box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
        }
        div[data-testid="stMetric"]:hover {
            border-color: #c7ddc8;
            box-shadow: 0 3px 10px rgba(16, 24, 40, 0.08);
        }

        /* Generic card */
        .css-card {
            background: var(--surface);
            padding: 18px;
            border-radius: 12px;
            box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
            margin-bottom: 16px;
            border: 1px solid var(--line-200);
        }

        /* Custom dashboard header */
        .custom-header {
            background: linear-gradient(135deg, #4CAF50 0%, #3f9644 100%);
            padding: 20px;
            border-radius: 14px;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            color: white;
            border: 1px solid rgba(255,255,255,0.18);
            box-shadow: 0 10px 20px rgba(16, 24, 40, 0.08);
        }
        .custom-header .logo-container {
            display: flex;
            gap: 12px;
            margin-right: 20px;
        }
        .custom-header .logo-box {
            background-color: white;
            height: 88px;
            width: 88px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: 2px solid rgba(255,255,255,0.2);
        }
        .custom-header .header-text h1 {
            color: white;
            margin: 0;
            font-size: 1.65rem;
            font-weight: 800;
        }
        .custom-header .header-text p {
            color: rgba(255,255,255,0.9);
            margin: 5px 0 0 0;
            font-size: 0.95rem;
            font-weight: 500;
        }

        /* Tabs style */
        div[data-baseweb="tab-list"] {
            background: var(--surface);
            border: 1px solid var(--line-200);
            border-radius: 10px;
            padding: 4px;
            gap: 4px;
        }
        button[data-baseweb="tab"] {
            border-radius: 8px !important;
            font-weight: 600;
            color: var(--ink-700);
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background: var(--brand-50) !important;
            color: #1f6f2a !important;
            border: 1px solid #c7ddc8 !important;
        }

        /* Dataframe and chart containers */
        div[data-testid="stDataFrame"],
        div[data-testid="stPlotlyChart"] {
            background: var(--surface);
            border: 1px solid var(--line-200);
            border-radius: 12px;
            padding: 8px;
            box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
        }
        </style>
    """, unsafe_allow_html=True)

def card_start(title=None):
    st.markdown(f"""<div class="css-card">""", unsafe_allow_html=True)
    if title:
        st.markdown(f"### {title}")

def card_end():
    st.markdown("</div>", unsafe_allow_html=True)
