@echo off
setlocal
cd /d %~dp0

set "TARGET=%~dp0start_monitoring.bat"
set "WORKDIR=%~dp0"
set "ICON=%~dp0ui_server.exe"
set "SHORTCUT_NAME=Predictive Maintenance Monitoring.lnk"

if not exist "%TARGET%" (
  echo File launcher tidak ditemukan: %TARGET%
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
 "$ws=New-Object -ComObject WScript.Shell; " ^
 "$desktop=[Environment]::GetFolderPath('Desktop'); " ^
 "$lnk=Join-Path $desktop '%SHORTCUT_NAME%'; " ^
 "$sc=$ws.CreateShortcut($lnk); " ^
 "$sc.TargetPath='%TARGET%'; " ^
 "$sc.WorkingDirectory='%WORKDIR%'; " ^
 "if (Test-Path '%ICON%') { $sc.IconLocation='%ICON%,0' }; " ^
 "$sc.Save(); " ^
 "Write-Output ('Shortcut dibuat: ' + $lnk)"

if errorlevel 1 (
  echo Gagal membuat shortcut desktop.
  exit /b 1
)

echo Shortcut desktop berhasil dibuat.
exit /b 0
