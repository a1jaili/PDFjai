@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt "pyinstaller>=6.12,<7"
if errorlevel 1 goto fail
set "PDFJAI_STATE_FILE=%TEMP%\PDFJai-test-%RANDOM%-%RANDOM%.json"
".venv\Scripts\python.exe" -m unittest -v
if errorlevel 1 goto fail
if exist "%PDFJAI_STATE_FILE%" del "%PDFJAI_STATE_FILE%"
set "PDFJAI_STATE_FILE="
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onefile --noupx --version-file version_info.txt --name PDFJai --icon PDFJaiApp.ico --add-data "PDFJaiApp.ico;." --add-data "PDFJai.ico;." --add-data "THIRD_PARTY_NOTICES.txt;." --add-data "COPYRIGHT.txt;." --collect-all pypdfium2 --collect-all pypdfium2_raw --collect-all tkinterdnd2 --copy-metadata pypdf --copy-metadata Pillow --copy-metadata pypdfium2 app.py
if errorlevel 1 goto fail
copy /Y README.md dist\README.md >nul
copy /Y COPYRIGHT.txt dist\COPYRIGHT.txt >nul
copy /Y THIRD_PARTY_NOTICES.txt dist\THIRD_PARTY_NOTICES.txt >nul
echo Build complete: dist\PDFJai.exe
echo The EXE is self-contained. Keep the license notices when distributing.
if /I not "%~1"=="/nopause" pause
exit /b 0
:fail
if defined PDFJAI_STATE_FILE if exist "%PDFJAI_STATE_FILE%" del "%PDFJAI_STATE_FILE%"
echo Build failed. Install Python 3.12 or review the error above.
if /I not "%~1"=="/nopause" pause
exit /b 1
