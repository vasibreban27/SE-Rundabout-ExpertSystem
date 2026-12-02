@echo off
cd /d "%~dp0"
"runtime\python.exe" -B ruleaza.py --verifica
set "project_exit=%errorlevel%"
echo.
pause
exit /b %project_exit%
