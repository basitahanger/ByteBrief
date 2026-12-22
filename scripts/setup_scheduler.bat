@echo off
rem Usage: scripts\setup_scheduler.bat [HH:MM]   (default 08:00 from settings)
cd /d "%~dp0.."
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -m src.scheduler create %1
exit /b %ERRORLEVEL%
