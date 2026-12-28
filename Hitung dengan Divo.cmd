@echo off
rem Seret file Excel (template Divo) atau proyek .divo ke ikon ini untuk menghitungnya.
setlocal
chcp 65001 >nul
if "%~1"=="" (
  echo Seret file Excel template Divo ke ikon ini untuk menghitungnya.
  goto selesai
)
call "%~dp0tools\siapkan.cmd"
if errorlevel 1 goto selesai
"%DIVO_ENV%\Scripts\python.exe" -m divo hitung "%~1" %2

:selesai
echo.
if not defined DIVO_TANPA_JEDA pause
