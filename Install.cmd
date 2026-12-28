@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
python -B "%~dp0install.py"
if errorlevel 1 echo Installation failed.
pause
