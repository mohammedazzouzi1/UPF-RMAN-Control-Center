@echo off
title Installer RMAN Control Center
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0INSTALL.ps1"
echo.
pause
