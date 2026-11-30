"""Verifica que cada credencial esté bien cargada, probándola contra su servicio.
Nunca muestra una clave: solo el principio, el final y el largo, para compararla.

Uso:
    uv run --with keyring --with google-api-python-client --with google-auth-oauthlib python herramientas/verificar.py
"""
import imaplib
import json
import smtplib
import sys
import urllib.error
import urllib.request
from pathlib import Path

import keyring

RAIZ = Path(__file__).parent.parent
SERVICIO = "prospeccion-stabled"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


def mascara(v):
    return f"{v[:6]}…{v[-2:]} ({len(v)} caracteres)" if v and len(v) > 10 else "(muy corta)"


def pedir(url, cabeceras=None, cuerpo=None):
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode() if cuerpo else None,
                                 headers={"Content-Type": "application/json", "User-Agent": UA, **(cabeceras or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "ignore")
    except OSError as e:
        return 0, str(e)


def google_maps(v):
    st, txt = pedir("https://mapstools.googleapis.com/mcp", {"X-Goog-Api-Key": v,
                    "Accept": "application/json, text/event-stream"},
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    if st == 200 and "search_places" in txt:
        return True, "acepta la clave"
    if "IP" in txt or "referer" in txt.lower():
        return False, "la clave tiene restricción por IP: agregá la IP de esta PC o sacá la restricción"
    return False, f"rechazada ({st}): {txt[:120]}"


def openrouter(v):
    st, txt = pedir("https://openrouter.ai/api/v1/key", {"Authorization": f"Bearer {v}"})
    if st == 200:
        d = json.loads(txt).get("data", {})
        tope = d.get("limit")
        return True, f"válida · gastado US$ {d.get('usage', 0):.2f}" + (f" de US$ {tope}" if tope else " (sin tope)")
    return False, f"rechazada ({st})"


def google_places(v):
    """La búsqueda directa (herramientas/prospectar.py) usa Places API (New) con la misma clave."""
    st, txt = pedir("https://places.googleapis.com/v1/places:searchText",
                    {"X-Goog-Api-Key": v, "X-Goog-FieldMask": "places.id"},
                    {"textQuery": "importadora en Santa Cruz de la Sierra, Bolivia", "pageSize": 1})
    if st == 200:
        return True, "habilitada (prospectar.py funciona)"
    if st == 403:
        return False, ("falta habilitar «Places API (New)» en Google Cloud o agregarla a las "
                       "restricciones de la clave (lo hace el administrador; ver README)")
    return False, f"rechazada ({st}): {txt[:120]}"


def smtp(v):
    cfg = json.loads((RAIZ / "campana" / "config.json").read_text(encoding="utf-8-sig"))
    usuario = cfg.get("usuario", "")
    if "COMPLETAR" in usuario or not usuario:
        return False, "falta el email en campana/config.json"
    try:
        with smtplib.SMTP(cfg["host"], cfg["puerto"], timeout=30) as s:
            s.starttls()
            s.login(usuario, v)
        i = imaplib.IMAP4_SSL(cfg["imap_host"], cfg["imap_puerto"])
        i.login(usuario, v)
        i.logout()
        return True, f"entra a SMTP e IMAP como {usuario}"
    except smtplib.SMTPAuthenticationError:
        return False, f"Gmail rechaza la contraseña para {usuario}: ¿es una contraseña de aplicación?"
    except Exception as e:  # red, IMAP deshabilitado, etc.
        return False, f"{type(e).__name__}: {e}"


def calendar():
    guardado = keyring.get_password(SERVICIO, "google_calendar")
    if not guardado:
        return False, "falta autorizar (campana/agenda.py autorizar)"
    try:
        sys.path.insert(0, str(RAIZ / "campana"))
        import agenda
        from datetime import datetime, timedelta, timezone
        ahora = datetime.now(timezone.utc)
        agenda.ocupado(agenda.servicio(), ahora, ahora + timedelta(hours=1))
        return True, "autorizado y responde"
    except SystemExit as e:
        return False, str(e)
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


PRUEBAS = [("google_maps", "Google Maps (MCP)", google_maps), ("google_maps", "Google Places API", google_places),
           ("openrouter", "OpenRouter", openrouter), ("smtp", "Contraseña de aplicación (email)", smtp)]


def main():
    todo_ok = True
    for nombre, texto, prueba in PRUEBAS:
        v = keyring.get_password(SERVICIO, nombre)
        if not v:
            print(f"FALTA   {texto}")
            todo_ok = False
            continue
        ok, detalle = prueba(v)
        todo_ok &= ok
        muestra = f"({len(v)} caracteres)" if nombre == "smtp" else mascara(v)
        print(f"{'ok     ' if ok else 'ERROR  '} {texto}: {detalle} · {muestra}")
    ok, detalle = calendar()
    todo_ok &= ok
    print(f"{'ok     ' if ok else 'ERROR  '} Google Calendar: {detalle}")
    print("\nTodo bien." if todo_ok else "\nHay credenciales para corregir: volvé a correr el instalador y reemplazalas.")
    sys.exit(0 if todo_ok else 1)


if __name__ == "__main__":
    main()
