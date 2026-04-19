@echo off
setlocal

set "TASK_BG=PredictiveMaintenanceBackground"
set "TASK_UI=PredictiveMaintenanceMonitoring"

schtasks /Delete /TN "%TASK_BG%" /F >nul 2>nul
schtasks /Delete /TN "%TASK_UI%" /F >nul 2>nul

echo Task dihapus (jika ada):
echo - %TASK_BG%
echo - %TASK_UI%
exit /b 0
