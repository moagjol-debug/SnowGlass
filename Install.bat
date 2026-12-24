@echo off
setlocal
cd /d "%~dp0"
title SnowGlass Setup
if not exist "install.pyw" (echo Unpack the ZIP first, then run Install.bat & pause & exit /b 1)
set "PY="
py -3 -c "1" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "1" >nul 2>&1 && set "PY=python"
if defined PY goto run
echo Installing Python, please wait...
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY goto fail
:run
set "VENV=%LOCALAPPDATA%\Programs\SnowGlass\.venv"
if not exist "%VENV%\Scripts\python.exe" %PY% -m venv "%VENV%"
if errorlevel 1 goto fail
"%VENV%\Scripts\python.exe" -c "import PySide6.QtWidgets" >nul 2>&1 && goto open
echo Preparing the installer, please wait a few minutes...
"%VENV%\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
:open
start "" "%VENV%\Scripts\pythonw.exe" install.pyw
exit /b 0
:fail
echo Setup failed. Check your internet and Python, then run this file again.
start https://www.python.org/downloads/
pause
exit /b 1
