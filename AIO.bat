@echo off
chcp 65001 >nul
cd /d "%~dp0"
title AIO - Google AI Pro Free Trial Suite

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ dan centang "Add Python to PATH".
  pause & exit /b 1
)

%PY% -c "import frida" >nul 2>&1
if errorlevel 1 (
  echo [!] Paket Python "frida" belum terpasang di perangkat ini.
  echo [*] Memasang dependensi dari requirements.txt ...
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo [X] Gagal memasang frida. Pastikan koneksi internet aktif dan pip berfungsi.
    pause & exit /b 1
  )
)

echo ============================================================
echo   AIO :: Google AI Pro Free Trial Suite (Portable)
echo ============================================================
echo   - Auto-connect ADB, MuMu Player / LDPlayer, dan Frida
echo   - Default scan 5 SKU utama (bisa ubah ke 19 SKU di menu)
echo   - Hanya menumpuk SKU yang benar-benar TERSEDIA (US$0.00)
echo ============================================================
echo.
echo --- Mendeteksi perangkat aktif ---
%PY% "AIO.py" --list-devices
echo.
set "SERIAL="
set /p "SERIAL=Tekan ENTER untuk otomatis (atau isi Nomor Seri): "
echo.

if "%SERIAL%"=="" (
  %PY% "AIO.py"
) else (
  %PY% "AIO.py" --serial "%SERIAL%"
)

echo.
pause
