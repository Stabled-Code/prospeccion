"""Registro de actividad: una fila por cada contacto con una empresa (email, LinkedIn, llamada)
y sus resultados. Es el historial de la secuencia; leads.csv guarda solo el estado actual.

Columnas de campana/actividad.csv:
    fecha, place_id, empresa, persona, canal, paso, destino, resultado, detalle

    canal      email · linkedin · llamada
    paso       1, 2, 3 para email y LinkedIn; vacío para llamadas
    resultado  salientes:   enviado · rebote · solicitud_enviada · mensaje_enviado ·
                            atendio · no_atendio · gatekeeper · numero_equivocado
               conversión:  respondio · interesado · reunion · no_interesado · baja

Una conversión se anota con el canal y paso del contacto que la produjo
(ej. respondió al email 2 → canal=email, paso=2, resultado=respondio).

Uso:
    python campana/actividad.py registrar --empresa "Prosermaco" --canal llamada --resultado gatekeeper \
        [--place-id ...] [--persona ...] [--paso N] [--destino ...] [--detalle ...] [--fecha AAAA-MM-DD]
    python campana/actividad.py historial "Prosermaco"
    python campana/actividad.py embudo [--desde AAAA-MM-DD]
"""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

AQUI = Path(__file__).parent
ACTIVIDAD = AQUI / "actividad.csv"
LEADS = AQUI.parent / "leads.csv"
COLUMNAS = ["fecha", "place_id", "empresa", "persona", "canal", "paso", "destino", "resultado", "detalle"]
CANALES = ["email", "linkedin", "llamada"]
SALIENTES = {"enviado", "rebote", "solicitud_enviada", "mensaje_enviado",
             "atendio", "no_atendio", "gatekeeper", "numero_equivocado"}
CONVERSIONES = ["respondio", "interesado", "reunion", "no_interesado", "baja"]
RESULTADOS = SALIENTES | set(CONVERSIONES)


def cargar():
    if not ACTIVIDAD.exists():
        return []
    with ACTIVIDAD.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def registrar(empresa, canal, resultado, place_id="", persona="", paso="", destino="",
              detalle="", fecha=None):
    if canal not in CANALES:
        raise ValueError(f"canal inválido: {canal} (usá {', '.join(CANALES)})")
    if resultado not in RESULTADOS:
        raise ValueError(f"resultado inválido: {resultado} (usá {', '.join(sorted(RESULTADOS))})")
    nuevo = not ACTIVIDAD.exists()
    with ACTIVIDAD.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        if nuevo:
            w.writeheader()
        w.writerow({"fecha": fecha or date.today().isoformat(), "place_id": place_id,
                    "empresa": empresa, "persona": persona, "canal": canal,
                    "paso": str(paso or ""), "destino": destino, "resultado": resultado,
                    "detalle": detalle})


def _buscar_lead(empresa):
    """Completa place_id y nombre exacto desde leads.csv si el nombre coincide sin ambigüedad."""
    if not LEADS.exists():
        return None
    with LEADS.open(encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    q = empresa.lower()
    hits = [r for r in filas if q in r["empresa"].lower()]
    return hits[0] if len(hits) == 1 else None


def historial(empresa):
    q = empresa.lower()
    filas = [r for r in cargar() if q in r["empresa"].lower()]
    if not filas:
        print(f"Sin actividad para «{empresa}».")
        return
    for r in sorted(filas, key=lambda r: r["fecha"]):
        paso = f" {r['paso']}" if r["paso"] else ""
        quien = f" · {r['persona']}" if r["persona"] else ""
        extra = f" · {r['detalle']}" if r["detalle"] else ""
        print(f"{r['fecha']}  {r['empresa'][:28]:28} {r['canal'] + paso:11} {r['resultado']:18}{quien}{extra}")


def embudo(desde=None):
    filas = [r for r in cargar() if not desde or r["fecha"] >= desde]
    if not filas:
        print("Todavía no hay actividad registrada.")
        return
    # por (canal, paso): empresas contactadas y empresas con cada conversión
    contactadas = defaultdict(set)
    conv = defaultdict(lambda: defaultdict(set))
    for r in filas:
        clave = (r["canal"], r["paso"])
        emp = r["place_id"] or r["empresa"].lower()
        if r["resultado"] in SALIENTES:
            contactadas[clave].add(emp)
        else:
            conv[clave][r["resultado"]].add(emp)
    claves = sorted(set(contactadas) | set(conv),
                    key=lambda k: (CANALES.index(k[0]), k[1] or "9"))
    print(f"{'Paso':12}{'Contactadas':>12}{'Respondieron':>14}{'Interesadas':>13}{'Reuniones':>11}{'Bajas':>8}")
    for canal, paso in claves:
        n = len(contactadas[(canal, paso)])
        c = conv[(canal, paso)]
        def celda(k):
            v = len(c[k])
            return f"{v} ({100 * v / n:.0f}%)" if n and v else str(v)
        nombre = f"{canal} {paso}".strip() if canal != "llamada" else "llamadas"
        print(f"{nombre:12}{n:>12}{celda('respondio'):>14}{celda('interesado'):>13}"
              f"{celda('reunion'):>11}{celda('baja'):>8}")
    total = {r["place_id"] or r["empresa"].lower() for r in filas}
    reun = {r["place_id"] or r["empresa"].lower() for r in filas if r["resultado"] == "reunion"}
    print(f"\nEmpresas con actividad: {len(total)} · con reunión: {len(reun)}"
          + (f" ({100 * len(reun) / len(total):.1f}%)" if total else ""))


def main():
    ap = argparse.ArgumentParser(description="Registro de actividad de la secuencia")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("registrar")
    r.add_argument("--empresa", required=True)
    r.add_argument("--canal", required=True, choices=CANALES)
    r.add_argument("--resultado", required=True, choices=sorted(RESULTADOS))
    for opcional in ("place-id", "persona", "paso", "destino", "detalle", "fecha"):
        r.add_argument(f"--{opcional}", default="")
    h = sub.add_parser("historial")
    h.add_argument("empresa")
    e = sub.add_parser("embudo")
    e.add_argument("--desde")
    a = ap.parse_args()

    if a.cmd == "registrar":
        if a.canal in ("email", "linkedin") and a.paso not in ("1", "2", "3"):
            raise ValueError("para email y LinkedIn indicá --paso 1, 2 o 3")
        empresa, place_id = a.empresa, a.place_id
        if not place_id:
            lead = _buscar_lead(a.empresa)
            if not lead:
                raise ValueError(f"«{a.empresa}» no aparece en leads.csv o coincide con varias "
                                 f"empresas: usá el nombre completo o --place-id")
            empresa, place_id = lead["empresa"], lead["place_id"]
        registrar(empresa, a.canal, a.resultado, place_id, a.persona, a.paso, a.destino,
                  a.detalle, a.fecha or None)
        print(f"Registrado: {a.fecha or date.today().isoformat()} · {empresa} · {a.canal} "
              f"{a.paso} · {a.resultado}")
    elif a.cmd == "historial":
        historial(a.empresa)
    else:
        embudo(a.desde)


if __name__ == "__main__":
    try:
        main()
    except ValueError as err:
        sys.exit(str(err))
