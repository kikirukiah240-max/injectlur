@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Collector 5 SKU Google AI Pro

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ terlebih dahulu.
  pause & exit /b 1
)

echo ============================================================
echo   Collector 5 SKU Uji Coba Gratis Google AI Pro
echo ============================================================
echo.
echo   Target SKU:
echo     1. g1.play.2tb.ai.student  (12 bulan)
echo     2. g1.2tb.ai.6months_eft   (6 bulan)
echo     3. g1.2tb.ai.4months_eft   (4 bulan)
echo     4. g1.play.2tb.ai          (3 bulan)
echo     5. g1.2tb.ai.2months_eft   (2 bulan)
echo.
echo   Alur: Scan ketersediaan dulu -^> pilih Tumpuk Semua / Pilih 1 / Pilih Beberapa
echo   TAGIHAN HARI INI: US$0.00
echo ============================================================
echo.
echo --- Mendeteksi perangkat MuMu/ADB ---
%PY% "collector.py" --list-devices
echo.
set "SERIAL="
set /p "SERIAL=Tekan ENTER untuk otomatis (atau isi Nomor Seri): "
echo.

if "%SERIAL%"=="" (
  %PY% "collector.py"
) else (
  %PY% "collector.py" --serial %SERIAL%
)

echo.
pause
