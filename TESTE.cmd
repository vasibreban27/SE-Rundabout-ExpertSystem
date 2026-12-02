@echo off
cd /d "%~dp0"
"runtime\python.exe" -B teste.py
set "project_exit=%errorlevel%"
echo.
pause
exit /b %project_exit%
