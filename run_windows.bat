@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo Install Python 3.12 from python.org and enable the Python Launcher.
        pause
        exit /b 1
    )
)
".venv\Scripts\python.exe" check_dependencies.py
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" app.py %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo PDFJai could not start. See the error above.
pause
exit /b 1
