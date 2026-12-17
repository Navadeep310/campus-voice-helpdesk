@echo off
setlocal
cd /d "%~dp0"
echo Campus Voice Helpdesk - Windows setup
echo This installs a per-user app and downloads missing local models (several GB).
set "PY=%LocalAppData%\Programs\Python\Python312\python.exe"
if exist "%PY%" goto setup
py -3.12 -V >nul 2>&1
if not errorlevel 1 goto launcher
echo Python 3.12 is required.
choice /m "Install Python 3.12 using Windows Package Manager"
if errorlevel 2 goto failed
winget install --id Python.Python.3.12 -e --scope user
if not exist "%PY%" goto failed
:setup
"%PY%" desktop.py --install
goto result
:launcher
py -3.12 desktop.py --install
:result
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup stopped. Check the message above. If needed install Python 3.12 and Ollama, then retry.
pause
exit /b 1
