@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if exist "app\start_scanner.py" cd /d "%~dp0app"
if exist "runtime\python.exe" (
  "runtime\python.exe" -X utf8 start_scanner.py
) else (
  echo Use the full PhD-Radar-Scanner.zip from GitHub Releases. Extract the entire folder first.
  pause
  exit /b 1
)
if errorlevel 1 pause
