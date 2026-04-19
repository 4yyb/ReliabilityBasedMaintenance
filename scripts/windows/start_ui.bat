@echo off
setlocal
cd /d %~dp0\..\..

if exist .venv\Scripts\activate (
    call .venv\Scripts\activate
)

streamlit run main.py --server.headless true --server.address 127.0.0.1 --server.port 8501
