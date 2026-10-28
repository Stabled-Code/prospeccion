#!/usr/bin/env bash
# Instalador del sistema de prospección para macOS. Doble clic en Finder
# (la primera vez: clic derecho → Abrir) o desde la terminal: ./Instalar.command
# Pasos: 1) Claude Code, uv y Python  2) copia del proyecto  3) Google Maps  4) OpenRouter y Enrich.so
#        5) SMTP  6) login de LinkedIn  7) Google Calendar  8) acceso directo en el escritorio
set -euo pipefail

ORIGEN="$(cd "$(dirname "$0")/.." && pwd)"
DESTINO="$HOME/prospeccion"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
export UV_PYTHON=3.12  # las versiones muy nuevas de Python no traen todas las librerías listas

paso() { printf '\n\033[36m== %s ==\033[0m\n' "$1"; }
tiene() { command -v "$1" >/dev/null 2>&1; }
cred() { (cd "$DESTINO" && uv run --quiet --with keyring python herramientas/credenciales.py "$@"); }
preguntar() {  # preguntar "Texto" "valor por defecto" -> imprime la respuesta
    local r
    read -r -p "$1 [$2]: " r </dev/tty
    printf '%s' "${r:-$2}"
}
obligatorio() {  # como preguntar, pero no acepta vacío
    local r=""
    while [ -z "$r" ]; do r="$(preguntar "$1" "$2")"; done
    printf '%s' "$r"
}
pedir_secreto() {  # pedir_secreto nombre "Texto"
    if cred tiene "$1"; then
        local r
        read -r -p "$2 ya está guardada. ¿Reemplazarla? (s/N): " r </dev/tty
        [[ "$r" =~ ^[sS] ]] || return 0
    fi
    local valor=""
    while [ -z "$valor" ]; do
        read -r -s -p "$2: " valor </dev/tty
        echo
        [ -n "$valor" ] || echo "Es obligatoria: sin ella la herramienta no funciona."
    done
    printf '%s' "$valor" | cred guardar "$1" --stdin
    valor=""
}
abrir() {  # abrir "Texto" url: ofrece abrir la página en el navegador
    local r
    read -r -p "$1 ¿Abrir $2 ahora? (S/n): " r </dev/tty
    [[ "$r" =~ ^[nN] ]] || open "$2"
}
guia_google() {
    cat <<'TXT'

Para Gmail o Google Workspace hace falta una "contraseña de aplicación"
(16 letras), no tu contraseña normal. Se crea una sola vez:

  1. Activá la verificación en dos pasos en tu cuenta de Google.
  2. Creá la contraseña de aplicación (nombre: "Prospección") y copiala.
  3. Si Google dice "The setting you are looking for is not available for your
     account", el admin de Workspace tiene que habilitarla en admin.google.com →
     Seguridad → Autenticación → Verificación en 2 pasos → tildar "Permitir que
     los usuarios activen la verificación en 2 pasos". Tarda unos minutos.

TXT
    abrir "Paso 1:" "https://myaccount.google.com/signinoptions/twosv"
    abrir "Paso 2:" "https://myaccount.google.com/apppasswords"
    echo "Si todavía no la podés crear, cerrá esta ventana y volvé a correr el"
    echo "instalador cuando esté habilitada (lo ya cargado se conserva)."
    echo "Pegala abajo con Cmd+V (no se ve al escribir)."
}
json_set() {  # json_set archivo clave.subclave valor [int]
    (cd "$DESTINO" && uv run --quiet python - "$@" <<'EOF'
import json, sys
ruta, clave, valor = sys.argv[1:4]
d = json.load(open(ruta, encoding="utf-8-sig"))
*camino, ultima = clave.split(".")
nodo = d
for c in camino:
    nodo = nodo[c]
nodo[ultima] = int(valor) if len(sys.argv) > 4 else valor
open(ruta, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
EOF
    )
}
json_get() {  # json_get archivo clave.subclave -> valor, o vacío si dice COMPLETAR
    (cd "$DESTINO" && uv run --quiet python -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8-sig"))
for c in sys.argv[2].split("."):
    d = d[c]
print("" if "COMPLETAR" in str(d) else d)' "$1" "$2")
}

# Todo dentro de main: bash lee el archivo completo antes de ejecutar.
main() {
paso "1/8 Programas necesarios (Claude Code, uv, Python)"
if ! tiene claude; then
    echo "Instalando Claude Code..."
    curl -fsSL https://claude.ai/install.sh | bash
fi
if ! tiene uv; then
    echo "Instalando uv (Python y el servidor de LinkedIn)..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
for c in claude uv; do
    tiene "$c" || { echo "No se pudo instalar $c. Instalalo a mano y volvé a correr el instalador."; exit 1; }
done
if ! uv python find 3.12 >/dev/null 2>&1; then
    echo "Instalando Python 3.12..."
    uv python install 3.12
fi
uv python find 3.12 >/dev/null 2>&1 || { echo "No se pudo instalar Python. Instalalo desde python.org y volvé a correr el instalador."; exit 1; }
echo "Claude Code, uv y Python ($(uv run --quiet python --version 2>&1)): ok"

paso "2/8 Copiando el proyecto a $DESTINO"
mkdir -p "$DESTINO"
# Al reinstalar se conservan los datos ya cargados en los config.json.
respaldo="$(mktemp -d)"
for f in config.json campana/config.json; do
    [ -f "$DESTINO/$f" ] && mkdir -p "$respaldo/$(dirname "$f")" && cp "$DESTINO/$f" "$respaldo/$f"
done
if [ "$ORIGEN" != "$DESTINO" ]; then
    # Los datos de leads y de llamadas son de cada persona: no se copian.
    rsync -a --exclude '.DS_Store' --exclude '__pycache__' --exclude 'instalador/' --exclude 'leads.csv' \
        --exclude 'campana/personalizacion.csv' --exclude 'campana/actividad.csv' --exclude 'analisis/*.csv' \
        "$ORIGEN/" "$DESTINO/"
fi
[ -f "$DESTINO/leads.csv" ] || head -n 1 "$ORIGEN/leads.csv" > "$DESTINO/leads.csv"
[ -f "$DESTINO/campana/personalizacion.csv" ] || head -n 1 "$ORIGEN/campana/personalizacion.csv" > "$DESTINO/campana/personalizacion.csv"
for f in config.json campana/config.json; do
    [ -f "$respaldo/$f" ] && (cd "$DESTINO" && uv run --quiet python herramientas/fusionar_config.py "$respaldo/$f" "$f")
done
rm -rf "$respaldo"
chmod +x "$DESTINO/iniciar.sh"

if [ "${ACTUALIZAR:-}" = "1" ]; then
    paso "Actualización: limpiando la caché del servidor de LinkedIn"
    uv cache clean mcp-server-linkedin >/dev/null 2>&1 || true
    echo "Verificando cada credencial contra su servicio..."
    (cd "$DESTINO" && uv run --quiet --with keyring --with google-api-python-client --with google-auth-oauthlib python herramientas/verificar.py) || true
    printf '\n\033[32mActualizado. Cerrá Claude y abrí "Prospección Stabled" de nuevo.\033[0m\n'
    return 0
fi

paso "3/8 Google Maps"
echo "API key de Google Cloud con acceso al MCP de Google Maps (mapstools.googleapis.com)."
pedir_secreto google_maps "API key de Google Maps"

paso "4/8 OpenRouter"
pedir_secreto openrouter "API key de OpenRouter (sk-or-v1-...)"
echo "Modelo: $(json_get config.json openrouter.modelo) (se cambia en config.json)"
echo "Enrich.so valida los emails antes de cargarlos."
pedir_secreto enrich_so "API key de Enrich.so"

paso "5/8 Email (SMTP)"
SMTP="campana/config.json"
v() { local x; x="$(json_get "$SMTP" "$1")"; printf '%s' "${x:-$2}"; }
json_set "$SMTP" nombre "$(obligatorio 'Nombre y apellido' "$(v nombre '')")"
json_set "$SMTP" rol "$(preguntar 'Rol' "$(v rol 'Business Development Representative')")"
json_set "$SMTP" usuario "$(obligatorio 'Tu email' "$(v usuario '')")"
host="$(preguntar 'Servidor SMTP' "$(v host smtp.gmail.com)")"
json_set "$SMTP" host "$host"
json_set "$SMTP" imap_host "${host/smtp./imap.}"
if [[ "$host" == *gmail* || "$host" == *google* ]] && ! cred tiene smtp; then guia_google; fi
pedir_secreto smtp "Contraseña de aplicación"

paso "6/8 LinkedIn"
linkedin_ok() { uvx mcp-server-linkedin@latest --status 2>&1 | grep -q "Session is valid"; }
if linkedin_ok; then
    echo "Sesión de LinkedIn: ok"
else
    echo "Hay que iniciar sesión en LinkedIn (obligatorio). Se abre un navegador."
    until linkedin_ok; do
        read -r -p "Enter para abrir el navegador de LinkedIn..." _ </dev/tty
        uvx mcp-server-linkedin@latest --login || true
    done
    echo "Sesión de LinkedIn: ok"
fi

paso "7/8 Google Calendar (para agendar reuniones)"
AGENDA=(uv run --quiet --with keyring --with google-api-python-client --with google-auth-oauthlib python campana/agenda.py)
agenda_ok() { (cd "$DESTINO" && "${AGENDA[@]}" estado) | grep -q "autorizado$"; }
if agenda_ok; then
    echo "Google Calendar: ok"
else
    echo "Se abre el navegador: elegí tu cuenta de Stabled y aceptá los permisos (obligatorio)."
    until agenda_ok; do
        read -r -p "Enter para abrir el navegador..." _ </dev/tty
        (cd "$DESTINO" && "${AGENDA[@]}" autorizar) || true
    done
    echo "Google Calendar: ok"
fi

paso "8/8 Acceso directo"
ATAJO="$HOME/Desktop/Prospección Stabled.command"
printf '#!/usr/bin/env bash\nexec "%s/iniciar.sh"\n' "$DESTINO" > "$ATAJO"
chmod +x "$ATAJO"

printf '\n\033[32mListo. Abrí "Prospección Stabled" en el escritorio.\033[0m\n'
echo "Verificando cada credencial contra su servicio..."
(cd "$DESTINO" && uv run --quiet --with keyring --with google-api-python-client --with google-auth-oauthlib python herramientas/verificar.py) || true
}

[ "${1:-}" = "--actualizar" ] && ACTUALIZAR=1
main "$@"
