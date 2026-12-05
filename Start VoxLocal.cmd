@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" "launch_voxlocal.py"
if errorlevel 1 pause
