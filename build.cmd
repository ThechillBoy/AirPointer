@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    call install.cmd || exit /b 1
)
".venv\Scripts\python.exe" scripts\release.py
exit /b %errorlevel%
