"""Agenda reuniones con prospectos en el Google Calendar del BDR, con link de Google Meet.

Uso (siempre con uv; trae las librerías de Google sin instalar nada global):
    A="uv run --with keyring --with google-api-python-client --with google-auth-oauthlib python campana/agenda.py"
    $A autorizar                                    # una sola vez: abre el navegador
    $A libre --dia 2026-10-30 [--duracion 30]       # horarios libres de ese día
    $A agendar --empresa "Madisa" --email rosalinda.peredo@madisa.com.bo --nombre "Rosalinda Peredo" \
        --inicio "2026-10-30 10:00" [--duracion 30] [--canal llamada] [--paso ""] [--detalle "..."]
    $A agendar ... --confirmar                      # sin --confirmar solo muestra qué haría

Permisos que pide: ver horarios libres/ocupados y crear eventos. No lee el contenido de
otras reuniones. La autorización queda en el almacén seguro del sistema.
"""
import argparse
import json
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import keyring

AQUI = Path(__file__).parent
CLIENTE = AQUI.parent / "herramientas" / "google_calendar_cliente.json"
CONFIG = AQUI / "config.json"
SERVICIO = "prospeccion-stabled"  # el mismo que herramientas/credenciales.py
CLAVE = "google_calendar"
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
PERMISOS = ["https://www.googleapis.com/auth/calendar.events",
            "https://www.googleapis.com/auth/calendar.freebusy"]

sys.path.insert(0, str(AQUI))
import actividad  # noqa: E402


def ajustes():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig")) if CONFIG.exists() else {}
    return {"zona": cfg.get("zona_horaria", "America/La_Paz"),
            "desde": cfg.get("agenda_desde", 9), "hasta": cfg.get("agenda_hasta", 18),
            "empresa_propia": cfg.get("empresa", "Stabled")}


def credenciales():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    guardado = keyring.get_password(SERVICIO, CLAVE)
    if not guardado:
        sys.exit("Falta autorizar Google Calendar: corré `agenda.py autorizar`.")
    cred = Credentials.from_authorized_user_info(json.loads(guardado), PERMISOS)
    if not cred.valid:
        cred.refresh(Request())
        keyring.set_password(SERVICIO, CLAVE, cred.to_json())
    return cred


def servicio():
    from googleapiclient.discovery import build
    return build("calendar", "v3", credentials=credenciales(), cache_discovery=False)


def autorizar():
    from google_auth_oauthlib.flow import InstalledAppFlow
    flujo = InstalledAppFlow.from_client_secrets_file(str(CLIENTE), PERMISOS)
    print("Se abre el navegador: elegí tu cuenta de Stabled y aceptá los permisos.")
    cred = flujo.run_local_server(port=0, prompt="consent", open_browser=True)
    keyring.set_password(SERVICIO, CLAVE, cred.to_json())
    print("Google Calendar: autorizado.")


def ocupado(svc, inicio, fin):
    r = svc.freebusy().query(body={"timeMin": inicio.isoformat(), "timeMax": fin.isoformat(),
                                   "items": [{"id": "primary"}]}).execute()
    return [(datetime.fromisoformat(b["start"]), datetime.fromisoformat(b["end"]))
            for b in r["calendars"]["primary"].get("busy", [])]


def libre(dia, duracion):
    a = ajustes()
    zona = ZoneInfo(a["zona"])
    d = date.fromisoformat(dia)
    t0 = datetime(d.year, d.month, d.day, a["desde"], tzinfo=zona)
    t1 = datetime(d.year, d.month, d.day, a["hasta"], tzinfo=zona)
    bloques = ocupado(servicio(), t0, t1)
    huecos, t = [], t0
    while t + timedelta(minutes=duracion) <= t1:
        fin = t + timedelta(minutes=duracion)
        if t >= datetime.now(zona) and not any(b0 < fin and t < b1 for b0, b1 in bloques):
            huecos.append(t.strftime("%H:%M"))
        t += timedelta(minutes=30)
    print(f"Libre el {dia} ({a['zona']}), reuniones de {duracion} min: "
          + (", ".join(huecos) if huecos else "sin horarios libres"))


def agendar(args):
    a = ajustes()
    zona = ZoneInfo(a["zona"])
    inicio = datetime.strptime(args.inicio, "%Y-%m-%d %H:%M").replace(tzinfo=zona)
    fin = inicio + timedelta(minutes=args.duracion)
    if inicio < datetime.now(zona):
        sys.exit("Ese horario ya pasó.")
    svc = servicio()
    choques = ocupado(svc, inicio, fin)
    if choques:
        sys.exit(f"Ese horario está ocupado en tu calendario ({choques[0][0]:%H:%M}–{choques[0][1]:%H:%M}). "
                 f"Mirá los libres con `agenda.py libre --dia {inicio:%Y-%m-%d}`.")
    titulo = args.titulo or f"{a['empresa_propia']} · {args.empresa}"
    evento = {
        "summary": titulo,
        "description": args.detalle or f"Reunión con {args.nombre or args.email} ({args.empresa}).",
        "start": {"dateTime": inicio.isoformat(), "timeZone": a["zona"]},
        "end": {"dateTime": fin.isoformat(), "timeZone": a["zona"]},
        "attendees": [{"email": args.email, **({"displayName": args.nombre} if args.nombre else {})}],
        "conferenceData": {"createRequest": {"requestId": uuid.uuid4().hex,
                                             "conferenceSolutionKey": {"type": "hangoutsMeet"}}},
        "reminders": {"useDefault": True},
    }
    print(f"Reunión: {titulo}\n  {DIAS[inicio.weekday()]} {inicio:%d/%m/%Y %H:%M}–{fin:%H:%M} ({a['zona']})\n"
          f"  Invitado: {args.nombre or ''} <{args.email}>\n  Con link de Google Meet; Google le manda la invitación.")
    if not args.confirmar:
        print("Prueba: no se creó nada. Agregá --confirmar para agendar.")
        return
    creado = svc.events().insert(calendarId="primary", body=evento, conferenceDataVersion=1,
                                 sendUpdates="all").execute()
    meet = creado.get("hangoutLink", "")
    if args.interna:
        print(f"Agendada (reunión interna, no va al historial). Meet: {meet}\nEvento: {creado.get('htmlLink', '')}")
        return
    empresa, place_id = args.empresa, args.place_id
    if not place_id:
        lead = actividad._buscar_lead(args.empresa)
        if lead:
            empresa, place_id = lead["empresa"], lead["place_id"]
    actividad.registrar(empresa, args.canal, "reunion", place_id, args.nombre or "",
                        args.paso, args.email, f"{inicio:%Y-%m-%d %H:%M} · {meet}".strip(" ·"))
    print(f"Agendada. Meet: {meet}\nEvento: {creado.get('htmlLink', '')}")


def main():
    ap = argparse.ArgumentParser(description="Reuniones en Google Calendar")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("autorizar")
    sub.add_parser("estado")
    l = sub.add_parser("libre")
    l.add_argument("--dia", required=True)
    l.add_argument("--duracion", type=int, default=30)
    g = sub.add_parser("agendar")
    g.add_argument("--empresa", required=True)
    g.add_argument("--email", required=True)
    g.add_argument("--nombre", default="")
    g.add_argument("--inicio", required=True, help='"AAAA-MM-DD HH:MM", hora local')
    g.add_argument("--duracion", type=int, default=30)
    g.add_argument("--titulo", default="")
    g.add_argument("--detalle", default="")
    g.add_argument("--canal", default="llamada", choices=actividad.CANALES,
                   help="contacto que produjo la reunión")
    g.add_argument("--paso", default="")
    g.add_argument("--place-id", default="")
    g.add_argument("--confirmar", action="store_true")
    g.add_argument("--interna", action="store_true", help="reunión del equipo: no se anota en actividad.csv")
    args = ap.parse_args()
    if args.cmd == "autorizar":
        autorizar()
    elif args.cmd == "estado":
        print("Google Calendar:", "autorizado" if keyring.get_password(SERVICIO, CLAVE) else "FALTA autorizar")
    elif args.cmd == "libre":
        libre(args.dia, args.duracion)
    else:
        agendar(args)


if __name__ == "__main__":
    main()
