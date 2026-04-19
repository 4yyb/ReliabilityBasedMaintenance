@echo off
setlocal
cd /d %~dp0\..\..

echo [1/3] Cleaning old build artifacts...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [2/3] Building collector.exe...
pyinstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --name collector ^
  --collect-all mysql ^
  --collect-all mysql.connector ^
  --hidden-import mysql.connector.plugins.mysql_native_password ^
  --hidden-import mysql.connector.plugins.caching_sha2_password ^
  collector.py
if errorlevel 1 goto :error

echo [3/3] Building ui_server.exe...
pyinstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --name ui_server ^
  --collect-all streamlit ^
  --collect-all plotly ^
  --collect-all pandas ^
  --collect-all numpy ^
  --collect-all paho ^
  --collect-all mysql ^
  --collect-all mysql.connector ^
  --hidden-import mysql.connector.plugins.mysql_native_password ^
  --hidden-import mysql.connector.plugins.caching_sha2_password ^
  --hidden-import streamlit.web.cli ^
  --hidden-import streamlit.runtime.scriptrunner.magic_funcs ^
  --add-data "main.py;." ^
  --add-data "analysis.R;." ^
  --add-data "RunningHours.xlsx;." ^
  --add-data "kerusakanTruckloader.xlsx;." ^
  --add-data "modules;modules" ^
  --add-data "components;components" ^
  --add-data "services;services" ^
  --add-data "utils;utils" ^
  --add-data "assets;assets" ^
  --add-data "plots;plots" ^
  run_ui.py
if errorlevel 1 goto :error

echo.
echo Build sukses. File exe ada di folder: dist
echo - dist\collector.exe
echo - dist\ui_server.exe
goto :eof

:error
echo.
echo Build gagal. Pastikan dependency sudah terinstall:
echo pip install -r requirements.txt
echo pip install pyinstaller
exit /b 1
