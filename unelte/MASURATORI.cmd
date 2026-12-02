@echo off
cd /d "%~dp0.."
"runtime\python.exe" -B src\ruleaza.py --masuratori --k 30 --incalzire 1
set "project_exit=%errorlevel%"
echo.
pause
exit /b %project_exit%
