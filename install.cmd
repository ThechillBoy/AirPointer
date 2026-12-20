@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -c "import sys, platform; assert sys.version_info[:2] == (3, 13) and platform.machine() == 'AMD64'" >nul 2>&1
    if errorlevel 1 (
        echo AirPointer needs Python 3.13 x64 on PATH.
        exit /b 1
    )
    python -m venv .venv || exit /b 1
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys,struct;assert sys.version_info[:2]==(3,13) and struct.calcsize('P')==8" || exit /b 1
"%PY%" -m pip install --dry-run --only-binary=:all: -r requirements.txt || exit /b 1
"%PY%" -m pip install --only-binary=:all: -r requirements.txt || exit /b 1
"%PY%" -m pip check || exit /b 1
"%PY%" main.py --self-test || exit /b 1
echo AirPointer is ready. Launch with run.cmd
