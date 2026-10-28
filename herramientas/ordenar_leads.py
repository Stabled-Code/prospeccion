"""Ordena leads.csv con las filas mas nuevas primero.

Motivo: las corridas agregan filas al final del archivo, asi que al abrirlo uno
ve las empresas viejas y parece que no se actualizo nada. Ordenado por `fecha`
descendente, lo ultimo levantado queda arriba.

Estable: dentro de la misma fecha, las filas mantienen su orden original (las
enriquecidas con web/email/LinkedIn van primero, que es como las escribe
cargar_leads.py).

No cambia ningun dato: solo reordena. Antes de escribir compara la lista de
filas contra la original y aborta si no son identicas como multiset.

Uso: uv run python herramientas/ordenar_leads.py
"""
import csv
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).parent.parent
LEADS = RAIZ / "leads.csv"

CABECERAS = ["fecha", "pais", "ciudad", "empresa", "tipo", "rubro", "place_id", "link_maps", "telefonos", "web", "email", "linkedin_url", "linkedin_tamano", "linkedin_sector", "estado_envio", "fecha_envio", "estado_linkedin", "fecha_contacto_linkedin"]


def clave(r):
    return (r.get("fecha") or "").strip()


def main():
    with LEADS.open(encoding="utf-8", newline="") as fh:
        lector = csv.DictReader(fh)
        if lector.fieldnames != CABECERAS:
            raise SystemExit(f"cabeceras inesperadas: {lector.fieldnames}")
        filas = list(lector)

    ordenadas = sorted(filas, key=clave, reverse=True)

    # el reordenamiento tiene que ser una permutacion exacta de lo que habia
    def huella(rs):
        return Counter(tuple((r.get(c) or "") for c in CABECERAS) for r in rs)

    if huella(filas) != huella(ordenadas):
        raise SystemExit("abortado: el reordenamiento cambiaria filas, no las reordena")

    if [clave(r) for r in filas] == [clave(r) for r in ordenadas]:
        print("ya estaba ordenado: no se toca")
        return

    tmp = LEADS.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CABECERAS)
        w.writeheader()
        w.writerows(ordenadas)
    tmp.replace(LEADS)

    por_fecha = Counter(clave(r) for r in ordenadas)
    print(f"filas: {len(ordenadas)} (verificadas: son las mismas, solo reordenadas)")
    for f in sorted(por_fecha, reverse=True):
        print(f"  {f}  {por_fecha[f]}")
    print(f"\narriba de todo ahora: {ordenadas[0]['empresa']} ({ordenadas[0]['ciudad']})")


if __name__ == "__main__":
    main()