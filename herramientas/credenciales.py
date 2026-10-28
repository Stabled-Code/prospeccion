"""Guarda y lee las credenciales del sistema en el almacén seguro del sistema operativo
(Llavero en macOS, Administrador de credenciales en Windows).

Uso (siempre con uv, que trae keyring sin instalar nada global):
    uv run --with keyring python herramientas/credenciales.py guardar google_maps
    uv run --with keyring python herramientas/credenciales.py estado
    uv run --with keyring python herramientas/credenciales.py entorno sh   # lo usa iniciar.sh
    uv run --with keyring python herramientas/credenciales.py entorno ps   # lo usa iniciar.ps1
"""
import argparse
import getpass
import json
import sys
from pathlib import Path

import keyring

SERVICIO = "prospeccion-stabled"
NOMBRES = {
    "google_maps": "API key de Google Maps",
    "openrouter": "API key de OpenRouter",
    "smtp": "contraseña SMTP",
    "enrich_so": "API key de Enrich.so",
}
CONFIG = Path(__file__).parent.parent / "config.json"


def leer(nombre):
    return keyring.get_password(SERVICIO, nombre)


def entorno(cfg):
    """Variables para abrir Claude Code con los MCP del proyecto y apuntando a OpenRouter."""
    faltan = [n for n in ("google_maps", "openrouter") if not leer(n)]
    if faltan:
        sys.exit("Faltan credenciales: " + ", ".join(NOMBRES[n] for n in faltan))
    o = cfg["openrouter"]
    variables = {
        "GOOGLE_MAPS_API_KEY": leer("google_maps"),
        "ANTHROPIC_BASE_URL": o["base_url"],
        "ANTHROPIC_AUTH_TOKEN": leer("openrouter"),
        "ANTHROPIC_API_KEY": "",
    }
    # Todos los alias de modelo de Claude Code (sonnet, opus, haiku, subagentes) apuntan a
    # los modelos de config.json: si quedara uno sin definir, OpenRouter serviría el
    # Claude real para las tareas internas (resúmenes, títulos, subagentes).
    if o.get("modelo"):
        for k in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                  "ANTHROPIC_DEFAULT_OPUS_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL"):
            variables[k] = o["modelo"]
    rapido = o.get("modelo_rapido") or o.get("modelo")
    if rapido:
        variables["ANTHROPIC_SMALL_FAST_MODEL"] = rapido
        variables["ANTHROPIC_DEFAULT_HAIKU_MODEL"] = rapido
    return variables


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("guardar")
    g.add_argument("nombre", choices=NOMBRES)
    g.add_argument("--stdin", action="store_true", help="leer el valor de la entrada estándar")
    t = sub.add_parser("tiene")
    t.add_argument("nombre", choices=NOMBRES)
    sub.add_parser("estado")
    e = sub.add_parser("entorno")
    e.add_argument("shell", choices=["sh", "ps"])
    args = ap.parse_args()

    if args.cmd == "guardar":
        valor = sys.stdin.read().rstrip("\r\n") if args.stdin else getpass.getpass(f"{NOMBRES[args.nombre]}: ")
        if not valor:
            sys.exit("Valor vacío, no se guardó nada.")
        keyring.set_password(SERVICIO, args.nombre, valor)
        print(f"Guardada: {NOMBRES[args.nombre]}")
    elif args.cmd == "tiene":
        sys.exit(0 if leer(args.nombre) else 1)
    elif args.cmd == "estado":
        for n, texto in NOMBRES.items():
            print(f"{'ok      ' if leer(n) else 'FALTA   '}{texto}")
    elif args.cmd == "entorno":
        cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
        for k, v in entorno(cfg).items():
            if args.shell == "sh":
                print(f"export {k}='" + v.replace("'", "'\\''") + "'")
            else:
                print(f"$env:{k} = '" + v.replace("'", "''") + "'")


if __name__ == "__main__":
    main()
