@echo off
rem Removes the daily ByteBrief task. Your data and reports are kept.
cd /d "%~dp0.."
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -m src.scheduler remove
exit /b %ERRORLEVEL%
