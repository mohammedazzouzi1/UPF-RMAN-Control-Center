@echo off
title Arreter RMAN Control Center
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0STOP_RMAN.ps1"
echo.
pause
