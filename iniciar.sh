#!/usr/bin/env bash
# Abre Claude Code en esta carpeta con los MCP del proyecto y apuntando a OpenRouter.
# Solo afecta a esta sesión: el resto de Claude Code en la máquina queda igual.
set -euo pipefail
cd "$(dirname "$0")"

# Configuración de Claude Code propia de esta herramienta: no choca con una sesión
# de claude.ai ya iniciada ni carga los MCP globales de la máquina.
export CLAUDE_CONFIG_DIR="$HOME/.prospeccion-claude"
# Python fijo: las versiones muy nuevas no traen todas las librerías listas.
export UV_PYTHON=3.12

entorno="$(uv run --quiet --with keyring python herramientas/credenciales.py entorno sh)"
eval "$entorno"
echo "✓ Claude Code -> OpenRouter (${ANTHROPIC_MODEL:-modelo por defecto})"
exec claude "$@"
