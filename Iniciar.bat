@echo off
rem Doble clic para abrir la herramienta (Claude Code con OpenRouter).
where wt >nul 2>nul
if %errorlevel%==0 (
  start "" wt powershell -NoExit -ExecutionPolicy Bypass -File "%~dp0iniciar.ps1"
) else (
  powershell -NoExit -ExecutionPolicy Bypass -File "%~dp0iniciar.ps1"
)
