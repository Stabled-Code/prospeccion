"""Envía la secuencia de 3 emails de Stabled, personalizada por empresa.

Uso:
    uv run --with keyring python campana/enviar_campana.py --tasa-hoy 6,90 --tasa-banco 7,10
    uv run --with keyring python campana/enviar_campana.py --tasa-hoy 6,90 --tasa-banco 7,10 --enviar

Sin --enviar es una prueba: muestra los emails y no manda nada.
Con --revisar solo revisa la bandeja: marca quién respondió en toda la secuencia
(también después del email 3) y lo anota en campana/actividad.csv.
Las tasas del día solo hacen falta para los emails 2 y 3; sin ellas, esos se saltean.

Flujo por empresa (estado_envio en leads.csv):
    ""  -> enviado_1 -> (dias_hasta_email2) -> enviado_2 -> (dias_hasta_email3) -> enviado_3
    Antes de los emails 2 y 3 revisa por IMAP si la persona respondió; si respondió,
    queda en "respondio" y no se le escribe más. También: "baja" y "rebote".

Cada segmento puede tener su propia secuencia: si el `tipo` del lead pertenece a un
segmento con "secuencia" en herramientas/segmentos.json (ej. facilitadores), se usan
los emails de campana/secuencia/<carpeta>/; si no, los generales.

Solo se escribe a empresas que tengan fila en campana/personalizacion.csv (la arma
Claude leyendo la web y LinkedIn de la empresa). La contraseña SMTP/IMAP se lee del
almacén seguro: uv run --with keyring python herramientas/credenciales.py guardar smtp
"""
import argparse
import csv
import imaplib
import json
import smtplib
import sys
import time
from datetime import date, timedelta
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

import keyring

import actividad  # campana/actividad.py: historial de cada contacto

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent / "herramientas"))
import ajustes  # noqa: E402  segmentos: gancho y secuencia de cada uno
LEADS = AQUI.parent / "leads.csv"
PERSONALIZACION = AQUI / "personalizacion.csv"
CONFIG = AQUI / "config.json"
SECUENCIA = AQUI / "secuencia"
SERVICIO = "prospeccion-stabled"  # el mismo que herramientas/credenciales.py
SIGUIENTE = {"": 1, "enviado_1": 2, "enviado_2": 3}


def cargar_config():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    if "COMPLETAR" in json.dumps(cfg):
        sys.exit("Falta completar campana/config.json (hay campos con COMPLETAR).")
    # Remitente y firma salen de nombre, rol y email; empresa y web son fijos.
    cfg["remitente"] = cfg["usuario"]
    cfg["nombre_remitente"] = f"{cfg['nombre']} · {cfg['empresa']}"
    cfg["firma"] = (f"{cfg['nombre']}\n{cfg['rol']} · {cfg['empresa']}\n"
                    f"{cfg['usuario']} · {cfg['web_empresa']}")
    return cfg


def plantilla(n, carpeta=""):
    ruta = SECUENCIA / carpeta / f"email{n}.txt"
    if not ruta.exists():  # el segmento no tiene ese email propio: va el general
        ruta = SECUENCIA / f"email{n}.txt"
    asunto, _, cuerpo = ruta.read_text(encoding="utf-8-sig").partition("\n---\n")
    return asunto.removeprefix("Asunto:").strip(), cuerpo.strip("\n")


def contrasena():
    valor = keyring.get_password(SERVICIO, "smtp")
    if not valor:
        sys.exit("Falta la contraseña SMTP. Guardala con: "
                 "uv run --with keyring python herramientas/credenciales.py guardar smtp")
    return valor


def numero(texto):
    """Acepta 6,90 · 6.90 · 20.000 · 20,000.50 · 20.000,50."""
    t = texto.strip().replace(" ", "")
    if "," in t and "." in t:
        decimal = "," if t.rfind(",") > t.rfind(".") else "."
        miles = "." if decimal == "," else ","
        t = t.replace(miles, "").replace(decimal, ".")
    elif "," in t:
        t = t.replace(",", ".")
    elif t.count(".") == 1 and len(t.split(".")[1]) == 3 or t.count(".") > 1:
        t = t.replace(".", "")
    return float(t)


def bs(valor, decimales=2):
    s = f"{valor:,.{decimales}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def datos_para(lead, p, tasas, cfg):
    empresa = p["empresa"] or lead["empresa"]
    seg = ajustes.segmento_de_tipo(lead.get("tipo", ""))[1]
    gancho = ""
    if p["productos"]:
        gancho = seg["gancho"].format(empresa=empresa, productos=p["productos"])
        # "desde <país>" solo tiene sentido para quien compra afuera.
        gancho += f" desde {p['pais_proveedor']}." if p["pais_proveedor"] and "import" in seg["gancho"] else "."
        if p["senal_frase"]:
            gancho += " " + p["senal_frase"].strip()
    linea_ahorro = ""
    if tasas and p["monto_tipico_usd"]:
        monto = numero(p["monto_tipico_usd"])
        ahorro = monto * (tasas[1] - tasas[0])
        if ahorro > 0:
            destino = f" a {p['pais_proveedor']}" if p["pais_proveedor"] else ""
            linea_ahorro = (f"En un pago de USD {bs(monto, 0)}{destino}, con la tasa de hoy "
                            f"la diferencia es de Bs {bs(ahorro, 0)} contra el banco.")
    return {
        "nombre": p["first_name"] or f"equipo de {empresa}",
        "empresa": empresa,
        "gancho": gancho,
        "linea_ahorro": linea_ahorro,
        "tasa_hoy": bs(tasas[0]) if tasas else "",
        "tasa_banco": bs(tasas[1]) if tasas else "",
        "firma": cfg["firma"],
        "_secuencia": seg.get("secuencia", ""),
    }


def renderizar(texto, datos):
    # Una línea que era solo un dato vacío (ej. {gancho} sin productos) se elimina.
    lineas = [l.format(**datos) for l in texto.split("\n")]
    return "\n".join(r for l, r in zip(texto.split("\n"), lineas) if r.strip() or not l.strip())


def armar(cfg, n, destino, datos):
    asunto, cuerpo = plantilla(n, datos.get("_secuencia", ""))
    msg = EmailMessage()
    msg["From"] = formataddr((cfg["nombre_remitente"], cfg["remitente"]))
    msg["To"] = destino
    msg["Subject"] = asunto.format(**datos)
    msg["Message-ID"] = make_msgid(domain=cfg["remitente"].split("@")[1])
    msg["List-Unsubscribe"] = f"<mailto:{cfg['remitente']}?subject=BAJA>"
    msg.set_content(renderizar(cuerpo, datos)
                    + "\n\n--\nSi no quieres recibir más emails, responde con la palabra BAJA.\n")
    return msg


def respondio(imap, email, desde):
    imap.select("INBOX", readonly=True)
    tipo, ids = imap.search(None, "FROM", f'"{email}"', "SINCE", desde.strftime("%d-%b-%Y"))
    return tipo == "OK" and bool(ids[0].split())


def _primer_envio(r):
    """Fecha del email 1 de esa empresa según actividad.csv (o la última conocida)."""
    fechas = [a["fecha"] for a in actividad.cargar()
              if a["place_id"] == r["place_id"] and a["canal"] == "email" and a["resultado"] == "enviado"]
    return date.fromisoformat(min(fechas) if fechas else r["fecha_envio"])


def revisar():
    """Revisa la bandeja para todas las empresas en secuencia y anota quién respondió."""
    cfg = cargar_config()
    with LEADS.open(encoding="utf-8") as f:
        lector = csv.DictReader(f)
        columnas, filas = lector.fieldnames, list(lector)
    with PERSONALIZACION.open(encoding="utf-8") as f:
        personal = {p["place_id"]: p for p in csv.DictReader(f) if p["place_id"]}
    en_curso = [r for r in filas if r["estado_envio"] in ("enviado_1", "enviado_2", "enviado_3")]
    if not en_curso:
        print("No hay empresas en secuencia.")
        return
    imap = imaplib.IMAP4_SSL(cfg["imap_host"], cfg["imap_puerto"])
    imap.login(cfg["usuario"], contrasena())
    nuevas = 0
    for r in en_curso:
        p = personal.get(r["place_id"]) or {}
        destino = p.get("email") or r["email"]
        if destino and respondio(imap, destino, _primer_envio(r)):
            paso = int(r["estado_envio"][-1])
            r["estado_envio"] = "respondio"
            actividad.registrar(r["empresa"], "email", "respondio", r["place_id"],
                                p.get("first_name", ""), paso, destino,
                                "detectado al revisar la bandeja")
            print(f"respondió {r['empresa']} <{destino}> (después del email {paso})")
            nuevas += 1
    imap.logout()
    with LEADS.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas)
        w.writeheader()
        w.writerows(filas)
    print(f"Revisadas {len(en_curso)} empresas en secuencia · respuestas nuevas: {nuevas}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enviar", action="store_true", help="enviar de verdad (sin esto es una prueba)")
    ap.add_argument("--tasa-hoy", help="tasa Stabled de hoy, Bs por dólar (ej. 6,90)")
    ap.add_argument("--tasa-banco", help="tasa del banco de hoy, Bs por dólar (ej. 7,10)")
    ap.add_argument("--revisar", action="store_true",
                    help="solo revisar respuestas en la bandeja (no envía nada)")
    args = ap.parse_args()
    if args.revisar:
        revisar()
        return
    if bool(args.tasa_hoy) != bool(args.tasa_banco):
        sys.exit("Pasá las dos tasas (--tasa-hoy y --tasa-banco) o ninguna.")
    tasas = (numero(args.tasa_hoy), numero(args.tasa_banco)) if args.tasa_hoy else None

    cfg = cargar_config()
    with LEADS.open(encoding="utf-8") as f:
        lector = csv.DictReader(f)
        columnas, filas = lector.fieldnames, list(lector)
    with PERSONALIZACION.open(encoding="utf-8") as f:
        personal = {p["place_id"]: p for p in csv.DictReader(f) if p["place_id"]}

    hoy = date.today()
    ya_hoy = sum(1 for r in filas if r["fecha_envio"] == hoy.isoformat() and r["estado_envio"].startswith("enviado"))
    cupo = max(cfg["limite_diario"] - ya_hoy, 0)

    lote, avisos = [], []
    for r in filas:
        n = SIGUIENTE.get(r["estado_envio"])
        if n is None:
            continue
        if r.get("fecha_contacto_linkedin") == hoy.isoformat():
            avisos.append(f"hoy ya hubo LinkedIn, el email queda para mañana: {r['empresa']}")
            continue
        p = personal.get(r["place_id"])
        destino = (p and p["email"]) or r["email"]
        if not destino:
            continue
        if not p:
            avisos.append(f"sin personalización: {r['empresa']} (pedile a Claude que la arme)")
            continue
        if n > 1:
            espera = cfg["dias_hasta_email2" if n == 2 else "dias_hasta_email3"]
            if date.fromisoformat(r["fecha_envio"]) + timedelta(days=espera) > hoy:
                continue
            if not tasas:
                avisos.append(f"email {n} pendiente sin tasas del día: {r['empresa']}")
                continue
        lote.append((r, p, n, destino))

    print(f"Para enviar: {len(lote)} · enviados hoy: {ya_hoy} · cupo: {cupo}")
    for a in avisos:
        print("  " + a)
    lote = lote[:cupo]

    if not args.enviar:
        for r, p, n, destino in lote:
            m = armar(cfg, n, destino, datos_para(r, p, tasas, cfg))
            print(f"\n=== Email {n} · {r['empresa']} <{destino}> ===\nAsunto: {m['Subject']}\n\n{m.get_content()}")
        print("\nPrueba: no se envió nada. Usá --enviar para mandar.")
        return

    def guardar():
        with LEADS.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=columnas)
            w.writeheader()
            w.writerows(filas)

    clave = contrasena()
    imap = None
    if any(n > 1 for _, _, n, _ in lote):
        try:
            imap = imaplib.IMAP4_SSL(cfg["imap_host"], cfg["imap_puerto"])
            imap.login(cfg["usuario"], clave)
        except (imaplib.IMAP4.error, OSError) as e:
            print(f"No pude revisar respuestas por IMAP ({e}); salteo los emails 2 y 3.")
            lote = [x for x in lote if x[2] == 1]
            imap = None

    with smtplib.SMTP(cfg["host"], cfg["puerto"], timeout=30) as smtp:
        smtp.starttls()
        smtp.login(cfg["usuario"], clave)
        for r, p, n, destino in lote:
            if n > 1 and respondio(imap, destino, _primer_envio(r)):
                r["estado_envio"] = "respondio"
                actividad.registrar(r["empresa"], "email", "respondio", r["place_id"],
                                    p["first_name"], n - 1, destino)
                print(f"respondió {r['empresa']} <{destino}>: no se le escribe más")
                guardar()
                continue
            try:
                smtp.send_message(armar(cfg, n, destino, datos_para(r, p, tasas, cfg)))
                r["estado_envio"] = f"enviado_{n}"
                resultado = "enviado"
                print(f"email {n}  {r['empresa']} <{destino}>")
            except smtplib.SMTPRecipientsRefused:
                r["estado_envio"] = "rebote"
                resultado = "rebote"
                print(f"rebote   {r['empresa']} <{destino}>")
            actividad.registrar(r["empresa"], "email", resultado, r["place_id"],
                                p["first_name"], n, destino)
            r["fecha_envio"] = hoy.isoformat()
            guardar()
            time.sleep(cfg["segundos_entre_envios"])
    if imap:
        imap.logout()


if __name__ == "__main__":
    main()
