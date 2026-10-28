"""Validación y búsqueda de emails con Enrich.so.

Enrich.so es la herramienta que ganó el test de hit rate del 2026-10-23/24
(ver analisis/hitrate/): validó bien 7/7 emails publicados y rechazó 7/7
direcciones inventadas. FullEnrich quedó descartado para esto (reverse lookup
0/7, cobertura 7/12 y un registro con la geografía corrupta) y BetterContact no
expone endpoint de empresa. Por eso la validación va acá y no en otra API.

Reglas que implementa este módulo:

  - Ningún email se da por bueno sin pasar por `validar()`. Si no valida, no se
    escribe en leads.csv: se deja vacío, como pide el CLAUDE.md.
  - Antes de validar un dominio se comprueba si es catch-all. En un dominio
    catch-all el servidor acepta cualquier dirección, así que "valid" no prueba
    nada. Ahí no se carga ningún email, por más que valide.
  - Se agotan los patrones baratos (1 crédito) antes del email-finder (10
    créditos), porque en la prueba dieron el mismo resultado cuando acertaron.
  - Si el proveedor no encuentra nada, cobra 0 créditos (pay-on-hit).

Credenciales: Llavero del sistema via herramientas/credenciales.py (nombre
"enrich_so"). Nunca en archivos ni en el chat.

Uso:
    uv run --with keyring python herramientas/enrich.py --verificar a@b.com
    uv run --with keyring python herramientas/enrich.py --catchall dominio.com
    uv run --with keyring python herramientas/enrich.py --persona Roque Gutierrez dominio.com
    uv run --with keyring python herramientas/enrich.py --saldo
    uv run --with keyring python herramientas/enrich.py --telefono https://www.linkedin.com/in/<perfil>
    uv run --with keyring python herramientas/enrich.py --email https://www.linkedin.com/in/<perfil> \
        --nombre "Nombre Apellido" --dominio empresa.com.bo
"""
import argparse
import json
import random
import re
import ssl
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import credenciales  # noqa: E402

BASE = "https://dev.enrich.so"
CTX = ssl.create_default_context()
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# Costo en créditos de cada llamada (documentado por el proveedor; el de
# email-finder es 10 y solo se cobra si encuentra).
CREDITOS = {"validar": 1, "email_finder": 10, "telefono": 500}

# Teléfonos de personas (Phone Finder): solo para búsquedas dirigidas que pide el usuario.
# Nunca se consulta dos veces a la misma persona y hay tope diario de búsquedas que
# cobran (PROSPECCION_MAX_TELEFONOS_DIA, default 10 = 5.000 créditos).
REGISTRO_TEL = Path(__file__).parent.parent / "analisis" / "enrich_telefonos.csv"


class EnrichError(RuntimeError):
    """Falla de red, de credencial o de rate limit. No se reintenta solo."""


def _pedir(metodo, ruta, cuerpo=None, timeout=60):
    key = credenciales.leer("enrich_so")
    if not key:
        raise EnrichError("falta la key de Enrich.so en el Llavero "
                          "(herramientas/credenciales.py guardar enrich_so)")
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    cabeceras = {"x-api-key": key, "User-Agent": UA, "Accept": "application/json"}
    if datos:
        cabeceras["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{BASE}{ruta}", data=datos, headers=cabeceras,
                                 method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        texto = e.read().decode("utf-8", "ignore")
        try:
            cuerpo_err = json.loads(texto or "{}")
        except json.JSONDecodeError:
            cuerpo_err = {"_crudo": texto[:200]}
        if e.code in (401, 403):
            raise EnrichError(f"credencial rechazada ({e.code}): {cuerpo_err}")
        if e.code == 429:
            raise EnrichError(f"rate limit ({e.code}): {cuerpo_err}")
        return e.code, cuerpo_err
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as e:
        raise EnrichError(f"falla de red: {e}") from e


def validar(email):
    """Valida una dirección. Devuelve resultado/confianza/créditos.

    resultado: "valid" (el buzón existe), "invalid" (no existe), "risky"
    (no se pudo determinar; en dominios catch-all es lo normal).
    """
    st, c = _pedir("POST", "/api/v3/email-validation", {"email": email})
    d = c.get("data") or {}
    return {"email": email, "resultado": d.get("result", f"?{st}"),
            "confianza": d.get("confidence", ""), "mensaje": d.get("message", ""),
            "creditos": (c.get("meta") or {}).get("creditsUsed", CREDITOS["validar"])}


def medir_dominio(dominio, intentos=5):
    """Clasifica el dominio en "catchall" | "validable" | "desconocido".

    Una sola sonda no alcanza: los servidores de estos dominios se caen a ratos
    y devuelven "risky" (no se pudo conectar), que NO significa que el dominio
    esté bien. Caso real: gruposalqui.com.bo devolvía "valid" para direcciones
    inventadas (catch-all) pero la mitad de las veces ni respondía, y una sonda
    suelta lo clasificaba como validable.

    Cinco sondas y no tres porque la respuesta es intermitente en los dos
    sentidos: equipetrol.com dio 3/3 "invalid" en una medición y "desconocido"
    en la siguiente, sin que el dominio hubiera cambiado. Con pocas sondas la
    clasificación es una muestra del servidor, no una propiedad del dominio.

    "desconocido" no es lo mismo que "validable". Si no se pudo comprobar el
    dominio, una validación posterior tampoco prueba nada. Ante la duda se falla
    cerrado: no se carga ningún email adivinado.
    """
    d = {"dominio": dominio, "estado": "desconocido", "sondas": [], "creditos": 0,
         "errores_api": []}
    for _ in range(intentos):
        falso = f"zz{random.randint(0, 9999999):07d}@{dominio}"
        r = validar(falso)
        d["sondas"].append({"email": falso, "resultado": r["resultado"],
                            "mensaje": r["mensaje"]})
        d["creditos"] += r["creditos"]
        # "?402" y compañía son la API rechazando la consulta (402 = sin
        # créditos), no un veredicto sobre el dominio. Confundirlos con
        # "el servidor no responde" hace buscar un problema de red donde hay
        # uno de facturación.
        if str(r["resultado"]).startswith("?"):
            d["errores_api"].append(str(r["resultado"]))
        # una dirección inventada que el servidor da por existente: prueba
        # suficiente de catch-all, no hace falta seguir
        elif r["resultado"] == "valid":
            d["estado"] = "catchall"
            return d
    if all(s["resultado"] == "invalid" for s in d["sondas"]):
        d["estado"] = "validable"
    return d


def _motivo_dominio(dom):
    """Por qué no se pudo concluir nada sobre el dominio, en castellano."""
    if dom["estado"] == "catchall":
        return "dominio catch-all: ninguna validación es concluyente"
    if dom["errores_api"]:
        codigos = sorted(set(dom["errores_api"]))
        cuales = ", ".join(codigos)
        if "?402" in codigos:
            return (f"la API rechazó las consultas ({cuales}): sin créditos en "
                    f"Enrich.so — no es un problema del dominio")
        return f"la API rechazó las consultas ({cuales})"
    return "no se pudo comprobar el dominio: el servidor no responde"


def es_catchall(dominio):
    """¿El dominio acepta cualquier dirección?

    Si el servidor da por buena una dirección inventada, el dominio es catch-all
    y entonces NINGUNA validación de ese dominio prueba nada: hay que dejar los
    emails adivinados vacíos. Ojo: que devuelva False no garantiza que se pueda
    validar — puede ser "desconocido" (servidor caído). Usá medir_dominio() si
    necesitás distinguir los tres casos.
    """
    return medir_dominio(dominio)["estado"] == "catchall"


def _sin_acentos(s):
    return "".join(ch for ch in unicodedata.normalize("NFKD", s)
                   if not unicodedata.combining(ch)).lower()


def _limpio(s):
    """Deja sólo caracteres válidos para la parte local de un email.

    Sin esto, un apellido compuesto ("Alba Santistevan", "Avila Paz", muy
    comunes en Bolivia) produce `jalba santistevan@dominio` — con un espacio
    adentro — y la API contesta 400: se pierden los 6 intentos y encima queda
    como si se hubieran probado.
    """
    return re.sub(r"[^a-z0-9]", "", _sin_acentos(s))


def patrones(nombre, apellido):
    """Patrones de email más comunes en Latinoamérica, por frecuencia esperada.

    Se prueban dos familias: el apellido completo tal como viene
    (`albasantistevan`) y sólo el primer apellido (`alba`). En Bolivia el
    apellido compuesto es lo normal, así que la segunda familia es la que suele
    acertar cuando el email usa un solo apellido.
    """
    n = _limpio(nombre)
    partes = [p for p in re.split(r"[\s-]+", _sin_acentos(apellido)) if p]
    a = _limpio(apellido)                       # albasantistevan
    a1 = _limpio(partes[0]) if partes else a    # alba
    if not n:
        return []
    inicial = n[0]
    candidatos = [f"{inicial}{a}", f"{n}.{a}", f"{n}", f"{a}", f"{n}{a}",
                  f"{inicial}.{a}"]
    if a1 != a:
        candidatos += [f"{inicial}{a1}", f"{n}.{a1}", f"{n}{a1}", f"{inicial}.{a1}"]
    vistos, salida = set(), []
    for c in candidatos:
        if c and c not in vistos:
            vistos.add(c)
            salida.append(c)
    return salida


def buscar_con_finder(nombre, apellido, dominio):
    """email-finder: el proveedor adivina el email a partir de nombre y dominio.

    Cuesta 10 créditos, pero si no encuentra nada cobra 0.
    """
    st, c = _pedir("POST", "/api/v3/email-finder",
                   {"firstName": nombre, "lastName": apellido, "domain": dominio})
    d = c.get("data") or {}
    email = d.get("email") or d.get("emailAddress") or ""
    return {"email": email, "creditos": (c.get("meta") or {}).get("creditsUsed", 0),
            "status": st}


def _registro_tel():
    import csv
    if not REGISTRO_TEL.exists():
        return []
    with REGISTRO_TEL.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def telefonos_de_persona(linkedin=None, email=None):
    """Phone Finder: teléfonos de una persona por URL de LinkedIn o email.

    500 créditos si encuentra; 0 si no. Devuelve {"telefonos": [...], "creditos", "cache"}.
    """
    import csv
    import os
    from datetime import date
    if not linkedin and not email:
        raise EnrichError("hace falta la URL de LinkedIn o el email de la persona")
    clave = (linkedin or email).strip().rstrip("/").lower()
    previas = _registro_tel()
    for r in previas:
        if r["clave"] == clave:
            return {"telefonos": [t for t in r["telefonos"].split(" | ") if t],
                    "creditos": 0, "cache": True}
    hoy = date.today().isoformat()
    tope = int(os.environ.get("PROSPECCION_MAX_TELEFONOS_DIA", "10"))
    # Solo cuentan las que cobraron: una búsqueda sin resultado es gratis.
    if sum(1 for r in previas if r["fecha"] == hoy and int(r["creditos"] or 0) > 0) >= tope:
        raise EnrichError(f"tope diario de {tope} teléfonos encontrados alcanzado "
                          f"({tope * CREDITOS['telefono']} créditos)")
    params = urllib.parse.urlencode({k: v for k, v in (("linkedin", linkedin), ("email", email)) if v})
    st, c = _pedir("GET", f"/api/v3/reverse-lookup/phones?{params}")
    if st == 402:
        raise EnrichError("sin créditos suficientes en Enrich.so")
    telefonos = ((c.get("data") or {}).get("phones") or []) if st == 200 else []
    meta = c.get("meta") or {}
    nueva = not REGISTRO_TEL.exists()
    REGISTRO_TEL.parent.mkdir(exist_ok=True)
    with REGISTRO_TEL.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fecha", "clave", "telefonos", "creditos", "status"])
        if nueva:
            w.writeheader()
        w.writerow({"fecha": hoy, "clave": clave, "telefonos": " | ".join(telefonos),
                    "creditos": meta.get("creditsUsed", 0), "status": st})
    return {"telefonos": telefonos, "creditos": meta.get("creditsUsed", 0), "cache": False,
            "restantes": meta.get("creditsRemaining")}


REGISTRO_EMAIL = Path(__file__).parent.parent / "analisis" / "enrich_emails.csv"


def _registro_email():
    import csv
    if not REGISTRO_EMAIL.exists():
        return []
    with REGISTRO_EMAIL.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _anotar_email(clave, tipo, email, creditos, detalle=""):
    import csv
    from datetime import date
    nueva = not REGISTRO_EMAIL.exists()
    REGISTRO_EMAIL.parent.mkdir(exist_ok=True)
    with REGISTRO_EMAIL.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fecha", "clave", "tipo", "email", "creditos", "detalle"])
        if nueva:
            w.writeheader()
        w.writerow({"fecha": date.today().isoformat(), "clave": clave, "tipo": tipo,
                    "email": email or "", "creditos": creditos, "detalle": detalle})


def emails_de_persona(linkedin, nombre=None, dominio=None):
    """Emails de una persona para la búsqueda dirigida.

    - profesional: con nombre y dominio de la empresa (patrones + email-finder, solo
      se devuelve si valida). Es el que sirve para la campaña.
    - personal: con la URL de LinkedIn (10 créditos si encuentra, 0 si no). Viene de
      la base del proveedor y no se re-verifica.
    Nunca repite una consulta ya hecha.
    """
    clave = linkedin.strip().rstrip("/").lower()
    previas = {(r["clave"], r["tipo"]): r for r in _registro_email()}
    salida = {"profesional": None, "personal": None, "creditos": 0, "notas": []}

    if nombre and dominio:
        k = (f"{clave}|{dominio.lower()}", "profesional")
        if k in previas:
            salida["profesional"] = previas[k]["email"] or None
            salida["notas"].append("profesional: ya consultado antes (0 créditos)")
        else:
            partes = nombre.split()
            email, det = email_de_persona(partes[0], partes[1] if len(partes) > 1 else partes[0], dominio)
            salida["profesional"] = email
            salida["creditos"] += det["creditos"]
            if not email:
                salida["notas"].append(f"profesional: {det.get('motivo', 'sin resultado')}")
            # Si el dominio no se pudo comprobar es un error de red o del servidor:
            # no se registra, así la próxima vez se vuelve a intentar.
            if email or det.get("estado_dominio") in ("validable", "catchall"):
                _anotar_email(k[0], "profesional", email, det["creditos"],
                              det.get("motivo", det.get("via", "")))

    k = (clave, "personal")
    if k in previas:
        salida["personal"] = previas[k]["email"] or None
        salida["notas"].append("personal: ya consultado antes (0 créditos)")
    else:
        st, c = _pedir("POST", "/api/v3/linkedin-to-personal-email", {"linkedinUrl": linkedin})
        if st == 402:
            raise EnrichError("sin créditos suficientes en Enrich.so")
        d = c.get("data") or {}
        email = d.get("personalEmail") if st == 200 and d.get("found") else None
        creditos = (c.get("meta") or {}).get("creditsUsed", 0)
        salida["personal"] = email
        salida["creditos"] += creditos
        _anotar_email(clave, "personal", email, creditos, "" if st == 200 else f"status {st}")
    return salida


def email_de_persona(nombre, apellido, dominio, usar_finder=True):
    """Devuelve el email verificado de una persona, o None. Nunca adivina.

    Orden: primero los patrones baratos (1 crédito cada uno), después el
    email-finder (10). Sólo se devuelve algo que haya dado "valid".

    Antes de probar nada mide el dominio. Si es catch-all devuelve None de
    entrada (ahí "valid" no prueba nada) y si no se pudo comprobar también,
    porque sin poder validar no hay forma de distinguir un buzón real de uno
    inventado.
    """
    detalle = {"persona": f"{nombre} {apellido}", "dominio": dominio,
               "intentos": [], "email": None, "creditos": 0}

    dom = medir_dominio(dominio)
    detalle["estado_dominio"] = dom["estado"]
    detalle["sondas_dominio"] = dom["sondas"]
    detalle["creditos"] += dom["creditos"]
    if dom["estado"] != "validable":
        detalle["motivo"] = _motivo_dominio(dom)
        return None, detalle

    for cand in patrones(nombre, apellido):
        email = f"{cand}@{dominio}"
        r = validar(email)
        detalle["creditos"] += r["creditos"]
        detalle["intentos"].append({"email": email, "via": "patrón", **r})
        if r["resultado"] == "valid":
            detalle["email"] = email
            detalle["via"] = "patrón + validación"
            return email, detalle
        # "?400" y compañía son respuestas de error, no veredictos: la dirección
        # no se llegó a evaluar. Sólo sirven para avisar, nunca para descartar.
        if str(r["resultado"]).startswith("?"):
            detalle["errores"] = detalle.get("errores", []) + [f"{email}: {r['resultado']}"]

    if usar_finder:
        f = buscar_con_finder(nombre, apellido, dominio)
        detalle["creditos"] += f["creditos"]
        detalle["intentos"].append({"email": f["email"] or "(nada)",
                                    "via": "email-finder", "resultado": "encontrado"
                                    if f["email"] else "nada", "creditos": f["creditos"]})
        if f["email"]:
            r = validar(f["email"])
            detalle["creditos"] += r["creditos"]
            detalle["intentos"].append({"email": f["email"], "via": "validación del hallazgo", **r})
            if r["resultado"] == "valid":
                detalle["email"] = f["email"]
                detalle["via"] = "email-finder + validación"
                return f["email"], detalle

    detalle["motivo"] = "ningún patrón validó y el finder no encontró nada"
    return None, detalle


def validar_los_de_la_web(dominio, emails):
    """Valida los emails publicados en la web de una empresa.

    Devuelve (buenos, detalle). `buenos` son los que se pudieron verificar como
    existentes; si va vacío significa "no verificados", que no es lo mismo que
    "no usables": un email publicado en la web de la empresa es evidencia por sí
    mismo (lo puso una persona), así que se puede cargar igual anotando en el
    `notas` que la validación no fue concluyente. La distinción importa porque
    en un dominio catch-all una validación no prueba nada, y ahí lo único que
    sostiene al email es que esté publicado.
    """
    detalle = {"dominio": dominio, "resultados": [], "creditos": 0}
    dom = medir_dominio(dominio)
    detalle["estado_dominio"] = dom["estado"]
    detalle["creditos"] += dom["creditos"]
    if dom["estado"] != "validable":
        detalle["motivo"] = _motivo_dominio(dom)
        return [], detalle
    buenos = []
    for e in emails:
        r = validar(e)
        detalle["creditos"] += r["creditos"]
        detalle["resultados"].append(r)
        if r["resultado"] == "valid":
            buenos.append(e)
    return buenos, detalle


def main():
    ap = argparse.ArgumentParser(description="Validación y búsqueda de emails (Enrich.so)")
    ap.add_argument("--verificar", nargs="+", metavar="EMAIL")
    ap.add_argument("--catchall", metavar="DOMINIO")
    ap.add_argument("--persona", nargs=3, metavar=("NOMBRE", "APELLIDO", "DOMINIO"))
    ap.add_argument("--web", nargs="+", metavar="EMAIL", help="validar emails publicados en una web")
    ap.add_argument("--saldo", action="store_true", help="créditos disponibles (gratis)")
    ap.add_argument("--email", metavar="LINKEDIN_URL",
                    help="emails de una persona: personal por LinkedIn y, con --nombre y --dominio, profesional")
    ap.add_argument("--nombre", help='nombre y apellido de la persona (para el email profesional)')
    ap.add_argument("--dominio", help="dominio de la web de la empresa, ej. madisa.com.bo")
    ap.add_argument("--telefono", metavar="LINKEDIN_URL",
                    help="teléfonos de una persona (500 créditos si encuentra, 0 si no)")
    args = ap.parse_args()

    try:
        if args.verificar:
            for e in args.verificar:
                r = validar(e)
                print(f"  {e:44} -> {r['resultado']:8} {r['confianza']:8} {r['mensaje']}")
        if args.catchall:
            dom = medir_dominio(args.catchall)
            dicho = {"catchall": "CATCH-ALL (validaciones inútiles)",
                     "validable": "se puede validar",
                     "desconocido": "SIN CONCLUIR"}
            print(f"  {args.catchall}: {dicho[dom['estado']]}")
            for s in dom["sondas"]:
                print(f"    {s['email']:44} -> {s['resultado']:8} {s['mensaje'][:44]}")
            if dom["estado"] != "validable":
                print(f"  por qué: {_motivo_dominio(dom)}")
            print(f"  créditos: {dom['creditos']}")
        if args.persona:
            nombre, apellido, dominio = args.persona
            email, detalle = email_de_persona(nombre, apellido, dominio)
            print(f"  persona: {detalle['persona']} @ {dominio}")
            print(f"  dominio: {detalle['estado_dominio']}")
            for i in detalle["intentos"]:
                print(f"    {i['via']:26} {i['email']:44} -> {i.get('resultado', '')}")
            print(f"  veredicto: {email or 'sin email verificable'}  ({detalle.get('motivo', '')})")
            print(f"  créditos: {detalle['creditos']}")
        if args.telefono:
            r = telefonos_de_persona(args.telefono)
            origen = "ya consultado antes (0 créditos)" if r["cache"] else f"Enrich.so ({r['creditos']} créditos)"
            print(f"  teléfonos: {' | '.join(r['telefonos']) or 'ninguno'}  · {origen}")
            if r.get("restantes") is not None:
                print(f"  créditos restantes: {r['restantes']}")
        if args.email:
            r = emails_de_persona(args.email, args.nombre, args.dominio)
            if args.nombre and args.dominio:
                print(f"  email profesional: {r['profesional'] or 'ninguno verificable'}")
            print(f"  email personal:    {r['personal'] or 'ninguno'}  (no verificado)")
            for n in r["notas"]:
                print(f"  · {n}")
            print(f"  créditos usados: {r['creditos']}")
        if args.saldo:
            print(f"  créditos disponibles: {_pedir('GET', '/api/v3/wallets/balance')[1]['data']['balance']}")
        if args.web:
            raise SystemExit("--web necesita el dominio: usá validar_los_de_la_web() desde código")
    except EnrichError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()