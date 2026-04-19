@echo off
setlocal

cd /d %~dp0

set "APP_DIR=%~dp0"
set "COLLECTOR=%APP_DIR%collector.exe"
set "UI_SERVER=%APP_DIR%ui_server.exe"
set "COLLECTOR_WD=%APP_DIR%collector_watchdog.bat"
set "UI_WD=%APP_DIR%ui_server_watchdog.bat"
set "LOG_DIR=%APP_DIR%logs"

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

if not exist "%COLLECTOR%" (
  echo collector.exe tidak ditemukan di:
  echo %COLLECTOR%
  exit /b 1
)

if not exist "%UI_SERVER%" (
  echo ui_server.exe tidak ditemukan di:
  echo %UI_SERVER%
  exit /b 1
)

if not exist "%COLLECTOR_WD%" (
  echo collector_watchdog.bat tidak ditemukan di:
  echo %COLLECTOR_WD%
  exit /b 1
)

if not exist "%UI_WD%" (
  echo ui_server_watchdog.bat tidak ditemukan di:
  echo %UI_WD%
  exit /b 1
)

tasklist /v | findstr /i "PM_COLLECTOR_WATCHDOG" >nul
if errorlevel 1 (
  start "PM_COLLECTOR_WATCHDOG" /min cmd /c "\"%COLLECTOR_WD%\""
)

tasklist /v | findstr /i "PM_UI_WATCHDOG" >nul
if errorlevel 1 (
  start "PM_UI_WATCHDOG" /min cmd /c "\"%UI_WD%\""
)

exit /b 0
