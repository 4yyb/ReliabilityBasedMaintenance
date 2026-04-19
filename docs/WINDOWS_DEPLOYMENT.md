# Windows Deployment Guide

Panduan ini untuk menjalankan aplikasi tanpa VSCode, dengan startup otomatis setelah restart/shutdown.

## 1. Build EXE di PC Windows

Disarankan build langsung di Windows (bukan di macOS), karena `.exe` harus dibangun dengan environment Windows.

1. Install Python 3.11/3.12 di Windows.
2. Buka `cmd` di root project.
3. Install dependency:
   - `pip install -r requirements.txt` (jika ada)
   - `pip install pyinstaller`
4. Jalankan build:
   - `scripts\windows\build_exe.bat`
5. Hasil build ada di:
   - `dist\collector.exe`
   - `dist\ui_server.exe`

## 2. Siapkan folder runtime

Buat folder deployment, contoh:
- `C:\PredictiveMaintenance`

Copy file berikut ke folder itu:
- `dist\collector.exe`
- `dist\ui_server.exe`
- `scripts\windows\collector_watchdog.bat`
- `scripts\windows\ui_server_watchdog.bat`
- `scripts\windows\start_background.bat`
- `scripts\windows\start_monitoring.bat`
- `scripts\windows\install_autostart_task.bat`
- `scripts\windows\uninstall_autostart_task.bat`
- `scripts\windows\debug_ui_server.bat`
- `scripts\windows\create_desktop_shortcut.bat`

Catatan:
- `start_monitoring.bat` akan menjalankan server + collector, lalu membuka browser ke `http://127.0.0.1:8501`.
- Menutup tab browser tidak menghentikan `collector.exe` atau `ui_server.exe`.
- `ui_server.exe` default bind ke `0.0.0.0` agar bisa diakses dari device lain dalam jaringan LAN.
- `collector_watchdog.bat` akan restart `collector.exe` otomatis jika proses berhenti.
- `ui_server_watchdog.bat` akan restart `ui_server.exe` otomatis jika proses berhenti.

## 3. Jalankan manual pertama kali

Di folder runtime:
- double click `start_monitoring.bat`

Cek:
1. Browser membuka dashboard.
2. Di Task Manager ada proses `collector.exe` dan `ui_server.exe`.

## 3.1 Buat shortcut di Desktop (untuk operator)

Di folder runtime:
- jalankan `create_desktop_shortcut.bat`

Hasil:
- Shortcut `Predictive Maintenance Monitoring.lnk` muncul di Desktop user.
- Operator cukup klik shortcut ini untuk membuka monitoring.

## 4. Aktifkan auto-start setelah restart/shutdown

Masih di folder runtime:
- Run `install_autostart_task.bat` (Run as Administrator jika diminta).

Ini membuat 2 Task Scheduler:
1. `PredictiveMaintenanceBackground`
   - Trigger: `ONSTART` (setiap PC menyala)
   - Action: jalankan `start_background.bat` (start watchdog collector + ui server)
2. `PredictiveMaintenanceMonitoring`
   - Trigger: `ONLOGON`
   - Action: jalankan `start_monitoring.bat` (buka browser monitoring)

## 5. Pastikan MySQL auto start

Agar data tidak terlewat setelah restart, service MySQL harus Auto Start.

1. Buka `services.msc`
2. Cari service MySQL (contoh: `MySQL80` atau `MySQL`).
3. Set `Startup type = Automatic`.
4. Start servicenya jika belum running.

Alternatif via command prompt (Admin), sesuaikan nama service:
- `sc config MySQL80 start= auto`
- `sc start MySQL80`

## 6. Akses dari device lain (LAN)

Karena server bind ke `0.0.0.0`, dashboard bisa diakses dari device lain dalam jaringan yang sama.

Di PC server:
1. Jalankan `ipconfig`
2. Ambil `IPv4 Address` (contoh: `192.168.1.20`)

Di device lain:
- Buka `http://192.168.1.20:8501`

### Jika tidak bisa diakses
1. Pastikan semua device berada di jaringan/subnet yang sama.
2. Izinkan port 8501 di Windows Firewall (Inbound Rule TCP 8501).
3. Pastikan tidak ada VPN yang mengisolasi local network.
4. Cek `ui_server.exe` sedang jalan di Task Manager.

Tips stabil:
- Gunakan DHCP reservation/static IP di router supaya IP server tidak berubah.
- Atau pakai hostname PC jika DNS lokal mendukung (contoh `http://NAMA-PC:8501`).

## 7. Troubleshooting UI "refused to connect"

Jika browser menampilkan `127.0.0.1 refused to connect`:

1. Jalankan `start_background.bat` dulu.
2. Cek file log:
   - `logs\ui_server.log`
   - `logs\collector.log`
3. Untuk debug interaktif, jalankan:
   - `debug_ui_server.bat`
   - Error akan tampil dan jendela tidak langsung tertutup.
4. Pastikan port 8501 tidak dipakai aplikasi lain:
   - `netstat -ano | findstr :8501`

Catatan lokasi folder:
- Task `ONSTART` (akun `SYSTEM`) bisa bermasalah jika runtime ada di folder user profile (`C:\Users\...`).
- Untuk produksi, lebih aman pakai folder netral seperti `C:\PredictiveMaintenance`.
- Setelah pindah folder, jalankan ulang `install_autostart_task.bat`.

## 8. Perilaku sistem setelah ini

1. Saat PC menyala, background service otomatis jalan.
2. Saat user login, browser otomatis membuka monitoring.
3. `collector.exe` tetap menerima MQTT dan menyimpan ke database walau tab browser ditutup.
4. Jika `collector.exe` berhenti, watchdog akan menjalankan ulang otomatis.
5. `ui_server.exe` tetap hidup sebagai server lokal dan akan auto-restart jika crash.
6. Browser di PC server bisa dibuka lagi kapan saja ke `http://127.0.0.1:8501`.
7. Device lain di jaringan bisa akses via `http://IP-PC-SERVER:8501`.

## 9. Stop / disable

Hapus auto-start task:
- `uninstall_autostart_task.bat`

Stop proses manual:
- lewat Task Manager, end task:
  - `collector.exe`
  - `ui_server.exe`
