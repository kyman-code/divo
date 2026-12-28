@echo off
rem Klik dua kali untuk membuka Divo. Proyek .divo juga bisa diseret ke ikon ini.
setlocal
chcp 65001 >nul
call "%~dp0tools\siapkan.cmd"
if errorlevel 1 (
  echo.
  if not defined DIVO_TANPA_JEDA pause
  exit /b 1
)
if "%~1"=="" (
  start "" "%DIVO_ENV%\Scripts\pythonw.exe" -m divo buka
) else (
  start "" "%DIVO_ENV%\Scripts\pythonw.exe" -m divo buka "%~1"
)
