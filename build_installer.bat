@echo off
setlocal
cd /d "%~dp0"
set "ISCC="
if defined INNO_ISCC if exist "%INNO_ISCC%" set "ISCC=%INNO_ISCC%"
if not defined ISCC for %%I in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 7\ISCC.exe" "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe") do if exist "%%~I" set "ISCC=%%~I"
if not defined ISCC for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do if not defined ISCC set "ISCC=%%I"
if not defined ISCC (
    echo Inno Setup compiler not found. Install Inno Setup from https://jrsoftware.org/isdl.php
    echo If installed in a custom location, set INNO_ISCC to the full path to ISCC.exe.
    goto fail
)
call build_windows.bat /nopause
if errorlevel 1 goto fail
if not exist "dist\PDFJai.exe" goto fail
if exist "installer\PDFJai-Setup.exe" del /q "installer\PDFJai-Setup.exe"
"%ISCC%" "PDFJai.iss"
if errorlevel 1 goto fail
if not exist "installer\PDFJai-Setup.exe" goto fail
echo.
echo Installer created: installer\PDFJai-Setup.exe
echo Portable version: dist\PDFJai.exe
if /I not "%~1"=="/nopause" pause
exit /b 0
:fail
echo Installer build failed. Review the error above.
if /I not "%~1"=="/nopause" pause
exit /b 1
