@echo off
rem Runs ByteBrief from the project folder, using .venv if it exists.
cd /d "%~dp0.."
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" main.py %*
exit /b %ERRORLEVEL%
