"""Lee la web de una empresa y devuelve, en pocas líneas, sus datos de contacto.

Reemplaza a Enrich.so y a leer el HTML con el modelo: todo se extrae acá, gratis
y sin gastar tokens. Baja la home y hasta dos páginas de contacto y saca:

  - emails publicados (se descartan los de plantilla y los de dominios sin MX),
  - teléfonos bolivianos válidos (links tel:, botones de WhatsApp y +591 en el texto),
  - LinkedIn y Facebook de la empresa,
  - título, descripción y las señales del segmento que aparecen en el texto.

Nunca adivina: solo devuelve lo que está publicado.

Uso:
    uv run --with phonenumbers python herramientas/web_contacto.py <url> [--segmento facilitadores]
    uv run --with phonenumbers python herramientas/web_contacto.py --mx contacto@empresa.com.bo
"""
import argparse
import html
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ajustes  # noqa: E402

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
MAX_BYTES = 600_000
REDES = ("facebook.com", "instagram.com", "wa.me", "whatsapp.com", "linktr.ee", "tiktok.com",
         "linkedin.com", "youtube.com", "twitter.com", "x.com", "google.com", "goo.gl")
EMAIL = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._%+-]{0,40}@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+")
# Direcciones que vienen con la plantilla del sitio o con librerías, no de la empresa.
EMAIL_BASURA = re.compile(
    r"(example|ejemplo|dominio|domain|tuempresa|yourcompany|sentry|wixpress|godaddy|email\.com$|"
    r"correo\.com$|pbminfo|noreply|no-reply|\.(png|jpe?g|gif|webp|svg|css|js)$)", re.I)
PAGINAS_CONTACTO = re.compile(r"contact|nosotros|about|quienes|sucursal", re.I)
_mx_cache = {}


def bajar(url, timeout=12):
    """Texto de una página. Si el certificado está roto, reintenta sin verificarlo."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es"})
    for contexto in (ssl.create_default_context(), ssl._create_unverified_context()):
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=contexto) as r:
                if "html" not in r.headers.get("Content-Type", "html"):
                    return "", r.geturl()
                crudo = r.read(MAX_BYTES)
                return crudo.decode(r.headers.get_content_charset() or "utf-8", "ignore"), r.geturl()
        except ssl.SSLError:
            continue
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLError):
                continue
            return "", url
        except (OSError, ValueError):
            return "", url
    return "", url


def dominio_de(url):
    host = urllib.parse.urlsplit(url if "//" in url else "//" + url).hostname or ""
    return host.lower().removeprefix("www.")


def es_red_social(url):
    d = dominio_de(url)
    return any(d == r or d.endswith("." + r) for r in REDES)


def tiene_mx(dominio):
    """¿El dominio recibe correo? Consulta DNS pública de Google (gratis, sin clave).

    True/False, o None si no se pudo consultar (ante la duda no se descarta).
    """
    dominio = dominio.lower().strip()
    if dominio in _mx_cache:
        return _mx_cache[dominio]
    url = "https://dns.google/resolve?" + urllib.parse.urlencode({"name": dominio, "type": "MX"})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=8) as r:
            d = json.loads(r.read().decode())
        res = any(a.get("type") == 15 for a in d.get("Answer", [])) if d.get("Status") in (0, 3) else None
    except (OSError, ValueError):
        res = None
    _mx_cache[dominio] = res
    return res


def texto_plano(pagina):
    t = re.sub(r"(?is)<(script|style|svg|noscript|template)[^>]*>.*?</\1>", " ", pagina)
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def _telefonos(pagina, texto):
    """Teléfonos bolivianos válidos publicados en la página, en formato de la columna."""
    try:
        import phonenumbers
    except ImportError:
        return []
    candidatos = []
    for m in re.finditer(r'href=["\']tel:([^"\']+)', pagina, re.I):
        candidatos.append((urllib.parse.unquote(m[1]), "web"))
    for m in re.finditer(r"(?:wa\.me/|whatsapp\.com/send/?\?(?:[^\"'>]*&(?:amp;)?)?phone=)\+?(\d{8,15})", pagina, re.I):
        candidatos.append(("+" + m[1] if m[1].startswith("591") else m[1], "web, whatsapp"))
    # En el texto solo lo que venga con el prefijo del país: sin él, el regex levanta
    # fechas, NIT y números de trámite.
    for m in re.finditer(r"\(?\+?\s?591\)?[\s.-]*\(?\d\)?(?:[\s.-]*\d){6,7}", texto):
        candidatos.append((m[0], "web"))
    salida, vistos = [], set()
    for crudo, fuente in candidatos:
        try:
            n = phonenumbers.parse(crudo, "BO")
        except phonenumbers.NumberParseException:
            continue
        if n.country_code != 591 or not phonenumbers.is_valid_number(n):
            continue
        clave = phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.E164)
        if clave not in vistos:
            vistos.add(clave)
            salida.append(f"{phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.INTERNATIONAL)} ({fuente})")
    return salida[:6]


def _emails(pagina, texto, dominio):
    encontrados = EMAIL.findall(html.unescape(urllib.parse.unquote(pagina))) + EMAIL.findall(texto)
    limpios, vistos = [], set()
    for e in encontrados:
        e = e.strip(".").lower()
        if e in vistos or EMAIL_BASURA.search(e):
            continue
        vistos.add(e)
        limpios.append(e)
    # Primero los del dominio de la empresa; los genéricos (gmail, hotmail) después.
    limpios.sort(key=lambda e: 0 if e.split("@")[1].endswith(dominio) else 1)
    buenos = [e for e in limpios[:8] if tiene_mx(e.split("@")[1]) is not False]
    return buenos[:4]


def _red(pagina, patron):
    m = re.search(patron, pagina, re.I)
    return html.unescape(m[0]).split("?")[0].rstrip("/") if m else ""


def analizar(url, senales=None):
    """Datos de contacto y descripción de la web de una empresa.

    Devuelve un dict con: web, ok, titulo, descripcion, emails, telefonos,
    linkedin, facebook, senales (las del segmento que aparecen) y puntos.
    """
    if "//" not in url:
        url = "https://" + url
    d = {"web": url, "ok": False, "titulo": "", "descripcion": "", "emails": [], "telefonos": [],
         "linkedin": "", "facebook": "", "senales": [], "puntos": 0}
    home, final = bajar(url)
    if not home and url.startswith("https://"):
        home, final = bajar("http://" + url[8:])
    if not home:
        return d
    d["ok"] = True
    dominio = dominio_de(final)
    paginas = [home]
    enlaces = []
    for m in re.finditer(r'href=["\']([^"\'#]+)["\']', home, re.I):
        destino = urllib.parse.urljoin(final, html.unescape(m[1]))
        if (dominio_de(destino) == dominio and PAGINAS_CONTACTO.search(destino)
                and destino.rstrip("/") != final.rstrip("/") and destino not in enlaces
                and not re.search(r"\.(pdf|jpe?g|png|zip)$", destino, re.I)):
            enlaces.append(destino)
    enlaces.sort(key=lambda u: 0 if re.search("contact", u, re.I) else 1)
    for destino in enlaces[:2]:
        pagina, _ = bajar(destino, timeout=8)
        if pagina:
            paginas.append(pagina)
    todo = "\n".join(paginas)
    texto = texto_plano(todo)

    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", home)
    d["titulo"] = re.sub(r"\s+", " ", html.unescape(m[1])).strip()[:90] if m else ""
    m = (re.search(r'(?is)<meta[^>]+(?:name|property)=["\'](?:og:)?description["\'][^>]*content=["\'](.*?)["\']', home)
         or re.search(r'(?is)<meta[^>]+content=["\'](.*?)["\'][^>]*(?:name|property)=["\'](?:og:)?description["\']', home))
    descripcion = re.sub(r"\s+", " ", html.unescape(m[1])).strip() if m else ""
    if len(descripcion) < 40:  # sin meta útil: el arranque del texto visible
        descripcion = texto_plano(home)[:400]
    d["descripcion"] = descripcion[:280]
    d["emails"] = _emails(todo, texto, dominio)
    d["telefonos"] = _telefonos(todo, texto)
    d["linkedin"] = _red(todo, r"https?://(?:[a-z]+\.)?linkedin\.com/company/[^\"'<>\s?]+")
    d["facebook"] = _red(todo, r"https?://(?:www\.|m\.)?facebook\.com/(?!sharer|share|tr\b|plugins|dialog)[^\"'<>\s]+")
    bajo = texto.lower()
    for palabra, puntos in (senales or {}).items():
        if palabra in bajo:
            d["senales"].append(palabra)
            d["puntos"] += puntos
    return d


def main():
    ap = argparse.ArgumentParser(description="Datos de contacto publicados en la web de una empresa")
    ap.add_argument("url", nargs="?")
    ap.add_argument("--segmento", help="segmento para puntuar las señales (ver segmentos.json)")
    ap.add_argument("--mx", metavar="EMAIL", nargs="+", help="solo comprobar que el dominio recibe correo")
    a = ap.parse_args()
    if a.mx:
        for e in a.mx:
            r = tiene_mx(e.split("@")[-1])
            print(f"{e}: {'recibe correo' if r else 'NO recibe correo (no cargar)' if r is False else 'no se pudo comprobar'}")
        return
    if not a.url:
        ap.error("pasá la URL de la empresa o --mx <email>")
    senales = ajustes.segmento(a.segmento)[1]["senales"] if a.segmento else {}
    d = analizar(a.url, senales)
    if not d["ok"]:
        sys.exit(f"No se pudo leer {a.url}")
    print(json.dumps({k: v for k, v in d.items() if v not in ("", [], 0)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
