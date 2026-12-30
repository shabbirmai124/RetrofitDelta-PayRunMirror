@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3.12 -m venv .venv
    if errorlevel 1 py -3 -m venv .venv
  )
)
if not exist ".venv\Scripts\python.exe" goto failed
if not exist ".venv\retrofit-ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
  echo ok> ".venv\retrofit-ready"
)
".venv\Scripts\python.exe" run.py --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check that Python 3.12 is installed and the first setup can reach PyPI.
echo Read README.md for manual setup and troubleshooting.
pause
exit /b 1
