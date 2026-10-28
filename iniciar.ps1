# Abre Claude Code en esta carpeta con los MCP del proyecto y apuntando a OpenRouter.
# Solo afecta a esta sesión: el resto de Claude Code en la máquina queda igual.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:Path += ";$env:USERPROFILE\.local\bin"

# Configuración de Claude Code propia de esta herramienta: no choca con una sesión
# de claude.ai ya iniciada ni carga los MCP globales de la máquina.
$env:CLAUDE_CONFIG_DIR = "$env:USERPROFILE\.prospeccion-claude"
# Python fijo: las versiones muy nuevas no traen todas las librerías listas (ej. pyyaml en 3.15).
$env:UV_PYTHON = "3.12"

$entorno = uv run --quiet --with keyring python herramientas\credenciales.py entorno ps
if ($LASTEXITCODE -ne 0) {
    Write-Host "Faltan credenciales. Volvé a correr el instalador." -ForegroundColor Red
    exit 1
}
$entorno | ForEach-Object { Invoke-Expression $_ }
Write-Host "Claude Code -> OpenRouter ($env:ANTHROPIC_MODEL)" -ForegroundColor Green
claude @args
