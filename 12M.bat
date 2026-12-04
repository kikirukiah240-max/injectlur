@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Aktivasi Uji Coba Tunggal 12M (Student)

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ terlebih dahulu.
  pause & exit /b 1
)

echo ============================================================
echo   Aktivasi Uji Coba Tunggal 12 Bulan (Tanpa Penumpukan)
echo ============================================================
echo.
echo   Target SKU tunggal: g1.play.2tb.ai.student
echo   TAGIHAN HARI INI: US$0.00
echo   Koneksi ADB, MuMu Player, dan Frida berjalan otomatis.
echo.
echo   Anda harus mengetuk [Langganan] DUA KALI secara manual.
echo   JANGAN putus koneksi jaringan saat "Sedang memproses".
echo ============================================================
echo.
echo --- Mendeteksi perangkat MuMu/ADB ---
%PY% "12M.py" --list-devices
echo.
set "SERIAL="
set /p "SERIAL=Tekan ENTER untuk otomatis (atau isi Nomor Seri): "
echo.

if "%SERIAL%"=="" (
  %PY% "12M.py"
) else (
  %PY% "12M.py" --serial %SERIAL%
)

echo.
pause
