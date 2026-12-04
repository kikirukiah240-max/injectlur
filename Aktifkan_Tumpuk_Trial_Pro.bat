@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Penumpukan Uji Coba Pro

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ terlebih dahulu.
  pause & exit /b 1
)

echo ============================================================
echo   Penumpukan Uji Coba Gratis Google AI Pro
echo ============================================================
echo.
echo   Fungsi skrip ini:
echo     1. memindai semua SKU uji coba Pro gratis yang diketahui
echo     2. mengurutkan berdasarkan durasi (terpendek di awal, terpanjang di akhir)
echo     3. membuka SATU halaman checkout dengan semuanya tertumpuk
echo.
echo   TAGIHAN HARI INI: US$0.00
echo.
echo   Anda harus mengetuk [Langganan] DUA KALI secara manual.
echo   JANGAN putus koneksi jaringan saat "Sedang memproses".
echo ============================================================
echo.
echo --- Perangkat online ---
%PY% "pro_trials.py" --list-devices
echo.
echo Salin nomor seri yang diinginkan (contoh: 127.0.0.1:16448)
set /p "SERIAL=Nomor Seri: "
if "%SERIAL%"=="" (
  echo.
  echo [X] Nomor seri wajib diisi saat beberapa perangkat sedang online.
  pause & exit /b 1
)
echo.

%PY% "pro_trials.py" --serial %SERIAL%

echo.
pause
