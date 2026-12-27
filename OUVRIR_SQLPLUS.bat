@echo off
title SQL*Plus - RMAN Groupe 4
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\powershell\fenetre.ps1" -Outil sqlplus
echo.
pause
