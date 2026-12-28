@echo off
rem Dipanggil oleh "Buka Divo" dan "Hitung dengan Divo". Pertama kali dijalankan, paket yang
rem dibutuhkan dipasang ke %USERPROFILE%\.divo-uji (butuh internet). Sesudahnya tidak butuh internet.
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH=%~dp0..\src"
if not defined DIVO_ENV set "DIVO_ENV=%USERPROFILE%\.divo-uji"
if exist "%DIVO_ENV%\siap.txt" exit /b 0

echo Menyiapkan Divo untuk pertama kali di "%DIVO_ENV%"...
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>nul
if errorlevel 1 (
  echo Divo membutuhkan Python 3.11 atau yang lebih baru dari python.org.
  exit /b 1
)
%PY% -m venv "%DIVO_ENV%" || goto gagal
"%DIVO_ENV%\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check highspy==1.16.1 numpy==2.5.5 openpyxl==3.1.5 || goto gagal
echo siap> "%DIVO_ENV%\siap.txt"
exit /b 0

:gagal
echo Penyiapan gagal. Periksa sambungan internet, lalu coba lagi.
exit /b 1
