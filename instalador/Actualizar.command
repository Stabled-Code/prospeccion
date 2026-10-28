#!/usr/bin/env bash
# Actualiza la herramienta ya instalada (programas, archivos nuevos y verificación). No borra datos.
exec "$(dirname "$0")/Instalar.command" --actualizar
