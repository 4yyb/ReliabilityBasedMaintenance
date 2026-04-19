@echo off
setlocal
cd /d %~dp0

set "APP_DIR=%~dp0"
set "EXE=%APP_DIR%collector.exe"
set "LOG_DIR=%APP_DIR%logs"
set "LOG_FILE=%LOG_DIR%\collector.log"

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

if not exist "%EXE%" (
  echo [%date% %time%] collector.exe tidak ditemukan: %EXE%>> "%LOG_FILE%"
  exit /b 1
)

:loop
echo.>> "%LOG_FILE%"
echo [%date% %time%] START collector.exe>> "%LOG_FILE%"
"%EXE%" >> "%LOG_FILE%" 2>&1
echo [%date% %time%] STOP collector.exe (exit code: %errorlevel%)>> "%LOG_FILE%"
timeout /t 5 /nobreak >nul
goto loop
