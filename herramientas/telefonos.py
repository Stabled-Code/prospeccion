"""Normaliza y ordena la columna `telefonos` de leads.csv.

Formato de la columna: entradas separadas por " | ", cada una
    <número> (<fuente>[, <tipo>][, ✓|✗ AAAA-MM-DD])
ej.: +591 4 4434888 (maps, fijo, ✓ 2026-10-26) | +591 72220449 (linkedin, móvil)

Fuentes, en orden de prioridad: web, maps, facebook, linkedin, otra ("enrich" queda
solo para leer números cargados antes; ya no se usa). "whatsapp" se conserva como dato.
Orden final: primero los que atendieron (✓), después los sin probar, al final los
que no existen (✗); dentro de cada grupo, por fuente.

Uso (Claude lo corre al cargar o actualizar teléfonos):
    uv run --with phonenumbers python herramientas/telefonos.py "<valor actual>" [BO|AR]
Imprime la columna ya normalizada.
"""
import re
import sys

import phonenumbers
from phonenumbers import PhoneNumberType, number_type

FUENTES = ["web", "maps", "enrich", "facebook", "linkedin", "otra"]
# Los datos van en el último paréntesis, si tiene letras o ✓/✗; "(4)" es parte del número.
ENTRADA = re.compile(r"^\s*(?P<num>.+?)\s*(?:\((?P<meta>[^()]*[^\d\s()+-][^()]*)\))?\s*$")


def tipo_de(numero):
    t = number_type(numero)
    if t == PhoneNumberType.MOBILE:
        return "móvil"
    if t == PhoneNumberType.FIXED_LINE:
        return "fijo"
    if t == PhoneNumberType.FIXED_LINE_OR_MOBILE:
        return "fijo o móvil"
    return ""


def normalizar(texto, region="BO"):
    vistos = {}
    for crudo in filter(str.strip, texto.split("|")):
        m = ENTRADA.match(crudo)
        if not m:
            continue
        meta = [p.strip() for p in (m["meta"] or "").split(",") if p.strip()]
        fuentes = [p for p in meta if p in FUENTES] or ["otra"]
        resultado = next((p for p in meta if p[:1] in "✓✗"), "")
        extra = [p for p in meta if p not in FUENTES and p[:1] not in "✓✗"
                 and p not in ("fijo", "móvil", "fijo o móvil")]
        try:
            n = phonenumbers.parse(m["num"], region)
        except phonenumbers.NumberParseException:
            n = None
        if n is not None and phonenumbers.is_valid_number(n):
            clave = phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.E164)
            mostrar = phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
            tipo = tipo_de(n)
        else:
            clave = mostrar = m["num"].strip()
            tipo = "formato inválido"
        e = vistos.setdefault(clave, {"num": mostrar, "fuentes": [], "tipo": tipo,
                                      "resultado": "", "extra": []})
        e["fuentes"] += [f for f in fuentes if f not in e["fuentes"]]
        e["extra"] += [x for x in extra if x not in e["extra"]]
        if resultado and (not e["resultado"] or resultado[2:] > e["resultado"][2:]):
            e["resultado"] = resultado  # gana el resultado de llamada más reciente

    def orden(e):
        grupo = {"✓": 0, "": 1, "✗": 2}[e["resultado"][:1]]
        return grupo, min(FUENTES.index(f) for f in e["fuentes"])

    salida = []
    for e in sorted(vistos.values(), key=orden):
        if len(e["fuentes"]) > 1 and "otra" in e["fuentes"]:
            e["fuentes"].remove("otra")
        e["fuentes"].sort(key=FUENTES.index)
        meta = ", ".join(e["fuentes"] + [t for t in [e["tipo"]] if t] + e["extra"]
                         + [r for r in [e["resultado"]] if r])
        salida.append(f"{e['num']} ({meta})")
    return " | ".join(salida)


if __name__ == "__main__":
    print(normalizar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "BO"))
