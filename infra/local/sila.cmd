@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if "%~1"=="" (
  .venv\Scripts\python.exe local.py check
) else (
  .venv\Scripts\python.exe local.py "%~1"
)
exit /b %errorlevel%
