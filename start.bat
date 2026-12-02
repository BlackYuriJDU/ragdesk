@echo off
rem Ragdesk one-click starter for Windows. Double-click this file.
title Ragdesk
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Python was not found.
  echo  Install it from https://www.python.org/downloads/ and tick "Add Python to PATH".
  echo.
  start "" https://www.python.org/downloads/
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo  First run: setting things up. This takes a few minutes...
  python -m venv .venv || goto :fail
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :fail
)

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo  Created your settings file: .env  ^(you can also change settings inside the app^)
)

echo.
echo  Starting Ragdesk... your browser will open at http://localhost:8000
echo  Keep this window open while you use Ragdesk. Close it to stop.
echo.
start "" /b cmd /c "timeout /t 8 >nul & start "" http://localhost:8000"
".venv\Scripts\python.exe" run.py
pause
exit /b 0

:fail
echo.
echo  Setup failed. Scroll up to see the error, or open an issue on GitHub.
pause
exit /b 1
