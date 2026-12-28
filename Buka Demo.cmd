@echo off
rem Klik dua kali untuk mencoba demo web di komputer ini. Butuh internet pada pemuatan pertama.
setlocal
chcp 65001 >nul
call "%~dp0tools\siapkan.cmd"
if errorlevel 1 (
  echo.
  if not defined DIVO_TANPA_JEDA pause
  exit /b 1
)
"%DIVO_ENV%\Scripts\python.exe" "%~dp0tools\demo.py" --buka
