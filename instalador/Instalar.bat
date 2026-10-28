@echo off
rem Doble clic para instalar el sistema de prospeccion.
rem Si hay Windows Terminal se abre ahi (Ctrl+V pega normal); si no, en la consola clasica.
where wt >nul 2>nul
if %errorlevel%==0 (
  start "" wt powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1"
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1"
)
