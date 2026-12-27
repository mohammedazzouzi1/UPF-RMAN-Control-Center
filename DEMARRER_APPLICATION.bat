@echo off
title Demarrer RMAN Control Center
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0START_RMAN.ps1"
echo.
pause
