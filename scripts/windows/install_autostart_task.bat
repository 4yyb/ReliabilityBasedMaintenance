@echo off
setlocal
cd /d %~dp0

set "TASK_BG=PredictiveMaintenanceBackground"
set "TASK_UI=PredictiveMaintenanceMonitoring"
set "RUN_BG=%~dp0start_background.bat"
set "RUN_UI=%~dp0start_monitoring.bat"

if not exist "%RUN_BG%" (
  echo File tidak ditemukan: %RUN_BG%
  exit /b 1
)

if not exist "%RUN_UI%" (
  echo File tidak ditemukan: %RUN_UI%
  exit /b 1
)

schtasks /Delete /TN "%TASK_BG%" /F >nul 2>nul
schtasks /Delete /TN "%TASK_UI%" /F >nul 2>nul

schtasks /Create ^
  /TN "%TASK_BG%" ^
  /SC ONSTART ^
  /TR "\"%RUN_BG%\"" ^
  /RU "SYSTEM" ^
  /RL HIGHEST ^
  /F
if errorlevel 1 (
  echo Gagal membuat task ONSTART.
  exit /b 1
)

schtasks /Create ^
  /TN "%TASK_UI%" ^
  /SC ONLOGON ^
  /TR "\"%RUN_UI%\"" ^
  /RL LIMITED ^
  /F

if errorlevel 1 (
  echo Gagal membuat task ONLOGON.
  exit /b 1
)

echo Task Scheduler berhasil dibuat:
echo - %TASK_BG% (ONSTART: start watchdog collector + ui server)
echo - %TASK_UI% (ONLOGON: buka monitoring di browser)
exit /b 0
