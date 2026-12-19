@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" src\lab.py
) else (
  python src\lab.py
)
if errorlevel 1 pause
