@echo off
setlocal
cd /d %~dp0

if "%STREAMLIT_PORT%"=="" set "STREAMLIT_PORT=8501"

call "%~dp0start_background.bat"
if errorlevel 1 exit /b 1

timeout /t 5 /nobreak >nul
start "" "http://127.0.0.1:%STREAMLIT_PORT%"

exit /b 0
