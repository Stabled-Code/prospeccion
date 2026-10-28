@echo off
rem Actualiza la herramienta ya instalada: programas (Python 3.12), archivos nuevos y verificacion.
rem No borra leads, historial, configuracion ni claves.
where wt >nul 2>nul
if %errorlevel%==0 (
  start "" wt powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1" -SoloActualizar
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1" -SoloActualizar
)
