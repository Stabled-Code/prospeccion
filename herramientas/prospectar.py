"""Corrida de prospección en un solo comando: Google Places + web de cada empresa.

Qué hace, sin gastar tokens del modelo:
  1. Busca en Google Places (Text Search) los términos del segmento, de a uno y
     ciudad por ciudad, y corta apenas junta las candidatas pedidas.
  2. Cada consulta ya trae teléfono y web (no hace falta una consulta por empresa).
  3. Descarta lo que ya está en leads.csv, los cierres definitivos, los minoristas
     y lo que cae fuera de la ciudad.
  4. Lee la web de cada candidata (herramientas/web_contacto.py): emails, más
     teléfonos, LinkedIn y las señales del segmento.
  5. Les pone puntaje y las deja en analisis/candidatas.json, ordenadas.

El modelo solo mira la tabla, descarta las que no son del segmento y carga el
resto con `agregar_leads.py analisis/candidatas.json --solo 1,2,5`.

No repite una búsqueda (término + ciudad) hecha en los últimos 30 días: el
registro está en analisis/consultas_maps.csv, que también lleva la cuenta del mes
para no pasar la franja gratuita de Google.

Uso:
    uv run --with keyring --with phonenumbers python herramientas/prospectar.py --segmento facilitadores
    ... prospectar.py --segmento importadores --ciudad "Santa Cruz" --max 10
    ... prospectar.py --segmento importadores --termino "importadora de llantas" --termino "lubricantes"
    ... prospectar.py --web analisis/candidatas.json --segmento importadores   (solo leer las webs)
    ... prospectar.py --estado                                                 (consultas usadas)

Requiere "Places API (New)" habilitada en el proyecto de Google Cloud de la clave.
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ajustes  # noqa: E402
import web_contacto  # noqa: E402

RAIZ = Path(__file__).parent.parent
LEADS = RAIZ / "leads.csv"
CANDIDATAS = RAIZ / "analisis" / "candidatas.json"
REGISTRO = RAIZ / "analisis" / "consultas_maps.csv"
COLUMNAS_REGISTRO = ["fecha", "segmento", "termino", "ciudad", "resultados", "nuevas"]
URL = "https://places.googleapis.com/v1/places:searchText"
# Teléfono y web suben la consulta al nivel "Enterprise" de Google: se paga por
# consulta (hasta 20 empresas cada una), no por empresa.
CAMPOS = ",".join("places." + c for c in (
    "id", "displayName", "formattedAddress", "nationalPhoneNumber", "internationalPhoneNumber",
    "websiteUri", "googleMapsUri", "primaryType", "primaryTypeDisplayName", "types",
    "businessStatus", "userRatingCount"))
CIUDADES = {
    "Santa Cruz de la Sierra": (-17.7833, -63.1821, 30000),
    "Cochabamba": (-17.3895, -66.1568, 25000),
    "La Paz": (-16.4897, -68.1193, 15000),
    "El Alto": (-16.5045, -68.1633, 15000),
}
FABRICA = re.compile(r"f[áa]bric|industria|manufactur", re.I)


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))


def clave_nombre(empresa, ciudad=""):
    return "".join(c for c in sin_acentos(f"{empresa}|{ciudad}") if c.isalnum() or c == "|")


def elegir_ciudades(pedidas):
    if not pedidas:
        return list(CIUDADES)
    salida = []
    for p in pedidas:
        q = sin_acentos(p)
        hits = [c for c in CIUDADES if sin_acentos(c).startswith(q) or q in sin_acentos(c)]
        if not hits:
            sys.exit(f"Ciudad desconocida: {p}. Las que hay: {', '.join(CIUDADES)}")
        # "La Paz" a secas incluye El Alto: ahí está la mayoría de las industrias.
        if hits == ["La Paz"]:
            hits = ["La Paz", "El Alto"]
        salida += [h for h in hits if h not in salida]
    return salida


def rectangulo(lat, lon, radio):
    dlat = radio / 111_320
    dlon = radio / (111_320 * math.cos(math.radians(lat)))
    return {"rectangle": {"low": {"latitude": lat - dlat, "longitude": lon - dlon},
                          "high": {"latitude": lat + dlat, "longitude": lon + dlon}}}


def clave_api():
    v = os.environ.get("GOOGLE_MAPS_API_KEY")
    if not v:
        import keyring
        v = keyring.get_password("prospeccion-stabled", "google_maps")
    if not v:
        sys.exit("Falta la API key de Google Maps (herramientas/credenciales.py guardar google_maps).")
    return v


def buscar(termino, ciudad, clave):
    """Una consulta de Text Search restringida a la ciudad. Devuelve la lista de places."""
    lat, lon, radio = CIUDADES[ciudad]
    cuerpo = {"textQuery": f"{termino} en {ciudad}, Bolivia", "languageCode": "es",
              "regionCode": "BO", "pageSize": 20, "locationRestriction": rectangulo(lat, lon, radio)}
    req = urllib.request.Request(URL, data=json.dumps(cuerpo).encode(), headers={
        "Content-Type": "application/json", "X-Goog-Api-Key": clave, "X-Goog-FieldMask": CAMPOS})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode() or "{}").get("places", [])
    except urllib.error.HTTPError as e:
        texto = e.read().decode("utf-8", "ignore")
        if e.code == 403:
            sys.exit("Google rechazó la consulta (403): falta habilitar «Places API (New)» en el proyecto "
                     "de Google Cloud de la clave, o la clave tiene restricción de APIs que no la incluye. "
                     "Es un cambio del administrador (ver README, «Google Cloud»). Mientras tanto, seguí "
                     "reglas/maps_mcp.md.")
        if e.code == 429:
            sys.exit("Google cortó por límite de consultas (429). No reintentes hoy.")
        sys.exit(f"Google Places respondió {e.code}: {texto[:200]}")
    except OSError as e:
        sys.exit(f"No se pudo consultar Google Places: {e}")


def leer_registro():
    if not REGISTRO.exists():
        return []
    with REGISTRO.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def anotar(segmento, termino, ciudad, resultados, nuevas):
    nuevo = not REGISTRO.exists()
    REGISTRO.parent.mkdir(exist_ok=True)
    with REGISTRO.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(COLUMNAS_REGISTRO)
        w.writerow([date.today().isoformat(), segmento, termino, ciudad, resultados, nuevas])


def conocidas():
    """place_id y nombres que ya están en leads.csv."""
    ids, nombres = set(), set()
    if LEADS.exists():
        with LEADS.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r.get("place_id"):
                    ids.add(r["place_id"])
                nombres.add(clave_nombre(r.get("empresa", ""), r.get("ciudad", "")))
    return ids, nombres


def descartar(p, seg):
    """Motivo para descartar un resultado de Maps, o "" si sirve."""
    nombre = p.get("displayName", {}).get("text", "")
    if p.get("businessStatus") == "CLOSED_PERMANENTLY":
        return "cerrada"
    if "Bolivia" not in p.get("formattedAddress", "Bolivia"):
        return "fuera de Bolivia"
    if FABRICA.search(nombre):
        return ""  # el nombre muestra que fabrica: se queda aunque Maps la tenga como comercio
    bajo = nombre.lower() + " "
    if any(x in bajo for x in seg.get("excluir_nombre", [])):
        return "nombre excluido"
    if p.get("primaryType") in seg.get("excluir_tipos", []):
        return "tipo excluido"
    return ""


def a_candidata(p, ciudad, seg):
    direccion = p.get("formattedAddress", "")
    if ciudad == "La Paz" and "El Alto" in direccion:
        ciudad = "El Alto"
    web = p.get("websiteUri", "")
    info = {"direccion": direccion, "tipo_maps": p.get("primaryTypeDisplayName", {}).get("text", ""),
            "resenas": p.get("userRatingCount", 0)}
    if web and web_contacto.es_red_social(web):
        info["red_social"], web = web, ""
    tel = p.get("internationalPhoneNumber") or p.get("nationalPhoneNumber") or ""
    return {"ciudad": ciudad, "empresa": p.get("displayName", {}).get("text", "").strip(),
            "tipo": seg["tipo"], "rubro": info["tipo_maps"].lower(), "place_id": p["id"],
            "link_maps": p.get("googleMapsUri", ""), "telefonos": f"{tel} (maps)" if tel else "",
            "web": web.split("?")[0] if web else "", "_info": info}


def enriquecer(c, seg):
    """Suma a la candidata lo publicado en su web y calcula el puntaje."""
    info = c.setdefault("_info", {})
    if c.get("web"):
        d = web_contacto.analizar(c["web"], seg["senales"])
        if d["ok"]:
            if d["emails"] and not c.get("email"):
                c["email"] = d["emails"][0]
                info["otros_emails"] = d["emails"][1:]
            if d["telefonos"]:
                c["telefonos"] = " | ".join(x for x in [c.get("telefonos", "")] + d["telefonos"] if x)
            if d["linkedin"] and not c.get("linkedin_url"):
                c["linkedin_url"] = d["linkedin"]
            info.update(descripcion=d["descripcion"], senales=d["senales"], puntos_web=d["puntos"],
                        facebook=d["facebook"])
        else:
            info["web_caida"] = True
    # Puntaje 0-100: primero que se la pueda llamar, después que sea del segmento.
    puntos = 0
    puntos += 25 if c.get("telefonos") else 0
    puntos += 5 if c.get("telefonos", "").count("(") > 1 else 0
    puntos += 15 if c.get("web") and not info.get("web_caida") else 0
    puntos += 15 if c.get("email") else 0
    puntos += min(info.get("puntos_web", 0), 30)
    puntos += 5 if c.get("linkedin_url") else 0
    puntos += 5 if (info.get("resenas") or 0) >= 15 else 0
    info["puntaje"] = puntos
    info.pop("puntos_web", None)
    return c


def enriquecer_todas(candidatas, seg):
    with ThreadPoolExecutor(max_workers=8) as ex:
        candidatas = list(ex.map(lambda c: enriquecer(c, seg), candidatas))
    candidatas.sort(key=lambda c: -c["_info"]["puntaje"])
    return candidatas


def tabla(candidatas):
    for n, c in enumerate(candidatas, 1):
        i = c["_info"]
        marcas = "".join(m for m, v in (("T", c.get("telefonos")), ("W", c.get("web")), ("E", c.get("email")),
                                        ("L", c.get("linkedin_url"))) if v)
        senales = ", ".join(i.get("senales", [])[:4])
        detalle = senales or (i.get("descripcion") or i.get("tipo_maps") or "")[:70]
        print(f"{n:>2} {i['puntaje']:>3} {marcas:<4} {c['empresa'][:38]:38} {c['ciudad'][:10]:10} {detalle}")


def guardar(candidatas):
    CANDIDATAS.parent.mkdir(exist_ok=True)
    CANDIDATAS.write_text(json.dumps(candidatas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def estado():
    filas, hoy = leer_registro(), date.today().isoformat()
    mes = [r for r in filas if r["fecha"][:7] == hoy[:7]]
    print(f"Consultas a Google Places: hoy {sum(1 for r in filas if r['fecha'] == hoy)} de "
          f"{tope_dia()} · este mes {len(mes)} de {tope_mes()}")
    por_seg = {}
    for r in mes:
        a = por_seg.setdefault(r["segmento"], [0, 0])
        a[0] += 1
        a[1] += int(r["nuevas"] or 0)
    for s, (n, nuevas) in por_seg.items():
        print(f"  {s}: {n} consultas · {nuevas} candidatas nuevas ({nuevas / n:.1f} por consulta)")


def tope_dia():
    return int(os.environ.get("PROSPECCION_MAX_MAPS_DIA", "30"))


def tope_mes():
    return int(os.environ.get("PROSPECCION_MAX_MAPS_MES", "900"))


def main():
    ap = argparse.ArgumentParser(description="Buscar empresas nuevas de un segmento (Places + web)")
    ap.add_argument("--segmento", help="importadores, exportadores, metalurgicas, facilitadores…")
    ap.add_argument("--ciudad", action="append", help="por defecto, las cuatro; se puede repetir")
    ap.add_argument("--termino", action="append", help="término propio en vez de los del segmento; se puede repetir")
    ap.add_argument("--max", type=int, help="candidatas a juntar (por defecto y como máximo, el tope de leads)")
    ap.add_argument("--repetir", action="store_true", help="permitir búsquedas ya hechas en los últimos 30 días")
    ap.add_argument("--web", metavar="JSON", help="no buscar: solo leer las webs de las candidatas de ese archivo")
    ap.add_argument("--estado", action="store_true", help="consultas usadas hoy y en el mes")
    a = ap.parse_args()

    if a.estado:
        return estado()
    nombre_seg, seg = ajustes.segmento(a.segmento)

    if a.web:
        candidatas = json.loads(Path(a.web).read_text(encoding="utf-8-sig"))
        for c in candidatas:
            c.setdefault("tipo", seg["tipo"])
        candidatas = enriquecer_todas(candidatas, seg)
        guardar(candidatas)
        tabla(candidatas)
        print(f"\n{len(candidatas)} candidatas en analisis/candidatas.json (webs leídas, 0 consultas a Google).")
        return

    tope = ajustes.max_leads()
    pedido = min(a.max or tope, tope)
    ciudades = elegir_ciudades(a.ciudad)
    terminos = a.termino or seg["terminos"]
    registro, hoy = leer_registro(), date.today()
    reciente = (hoy - timedelta(days=30)).isoformat()
    hechas = {(sin_acentos(r["termino"]), r["ciudad"]) for r in registro if r["fecha"] >= reciente}
    usadas_hoy = sum(1 for r in registro if r["fecha"] == hoy.isoformat())
    usadas_mes = sum(1 for r in registro if r["fecha"][:7] == hoy.isoformat()[:7])
    # Se recorre término por término y, dentro de cada uno, las ciudades: así una
    # corrida corta reparte entre ciudades en vez de agotar una sola.
    pendientes = [(t, c) for t in terminos for c in ciudades
                  if a.repetir or (sin_acentos(t), c) not in hechas]
    if not pendientes:
        sys.exit(f"Los términos de «{nombre_seg}» ya se buscaron en esas ciudades en los últimos 30 días. "
                 f"Pasá términos nuevos con --termino (rubros o productos puntuales) o agregalos a segmentos.json.")

    clave = clave_api()
    ids, nombres = conocidas()
    candidatas, consultas, ya_estaban, descartadas, corte, secas = [], 0, 0, 0, "", 0
    for termino, ciudad in pendientes:
        if len(candidatas) >= pedido:
            break
        if usadas_hoy + consultas >= tope_dia():
            corte = f"tope de {tope_dia()} consultas por día"
            break
        if usadas_mes + consultas >= tope_mes():
            corte = f"tope de {tope_mes()} consultas por mes (franja gratuita de Google)"
            break
        if secas >= 4:
            # Cuatro consultas seguidas sin nada nuevo: seguir es pagar por lo mismo.
            corte = "cuatro consultas seguidas sin empresas nuevas (probá otros términos con --termino)"
            break
        places = buscar(termino, ciudad, clave)
        consultas += 1
        nuevas = 0
        for p in places:
            c = a_candidata(p, ciudad, seg)
            k = clave_nombre(c["empresa"], c["ciudad"])
            if p["id"] in ids or k in nombres:
                ya_estaban += 1
                continue
            ids.add(p["id"])
            nombres.add(k)
            if descartar(p, seg):
                descartadas += 1
                continue
            candidatas.append(c)
            nuevas += 1
        secas = 0 if nuevas else secas + 1
        anotar(nombre_seg, termino, ciudad, len(places), nuevas)

    candidatas = enriquecer_todas(candidatas, seg)[:pedido]
    guardar(candidatas)
    tabla(candidatas)
    print(f"\nSegmento {nombre_seg} · {consultas} consultas a Google · {len(candidatas)} candidatas · "
          f"ya estaban {ya_estaban} · descartadas {descartadas}"
          f" · con teléfono {sum(1 for c in candidatas if c.get('telefonos'))}"
          f" · con email {sum(1 for c in candidatas if c.get('email'))}")
    print("Columnas: n · puntaje · T teléfono, W web, E email, L LinkedIn · empresa · ciudad · señales")
    if corte:
        print(f"Se cortó por {corte}.")
    if len(candidatas) < pedido and not corte:
        print("No quedan términos sin usar para este segmento: pasá otros con --termino.")
    print("Siguiente: revisá que sean del segmento y cargá las buenas con "
          "agregar_leads.py analisis/candidatas.json --solo <números>.")


if __name__ == "__main__":
    main()
