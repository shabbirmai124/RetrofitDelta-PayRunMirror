@echo off
setlocal
set "PY=%LOCALAPPDATA%\Programs\RetrofitDelta\runtime\python.exe"
if not exist "%PY%" set "PY=%LOCALAPPDATA%\Programs\PayRunMirror\runtime\python.exe"
if not exist "%PY%" (
  echo Install both desktop apps for this user before running this check.
  pause
  exit /b 2
)
"%PY%" -B "%~dp0device_check.py"
set "RC=%errorlevel%"
if not "%RC%"=="0" echo One or more checks failed or could not run.
pause
exit /b %RC%
