@echo off
setlocal
cd /d %~dp0

echo Menjalankan ui_server.exe (foreground debug mode)...
echo Jika ada error, akan tampil di jendela ini.
echo.

if not exist "%~dp0ui_server.exe" (
  echo ui_server.exe tidak ditemukan di:
  echo %~dp0ui_server.exe
  pause
  exit /b 1
)

"%~dp0ui_server.exe"
echo.
echo ui_server.exe berhenti (exit code: %errorlevel%)
pause
