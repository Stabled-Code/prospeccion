"""Lista de llamadas del día, armada desde leads.csv y campana/actividad.csv.

Evita que el modelo lea leads.csv entero: imprime solo las empresas a llamar hoy,
en orden. Prioridad:
  1. recibieron un email ayer o hace 3-4 días (el email es la excusa para llamar),
  2. tienen un teléfono confirmado (✓) y todavía no hubo conversación,
  3. nunca se las llamó (las más nuevas primero).
Quedan afuera las que pidieron la baja, las que ya tienen reunión o dijeron que
no, y las que se llamaron hoy o ayer.

Uso:
    uv run python herramientas/lista_llamadas.py [--max 20] [--segmento facilitadores] [--ciudad "Santa Cruz"]
"""
import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ajustes  # noqa: E402

RAIZ = Path(__file__).parent.parent
CIERRAN = {"reunion", "no_interesado", "baja"}


def leer(ruta):
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description="Lista de llamadas de hoy")
    ap.add_argument("--max", type=int, default=20)
    ap.add_argument("--segmento")
    ap.add_argument("--ciudad")
    a = ap.parse_args()
    hoy = date.today()
    seg = ajustes.segmento(a.segmento)[0] if a.segmento else None

    llamadas, cerradas = {}, set()
    for r in leer(RAIZ / "campana" / "actividad.csv"):
        k = r["place_id"] or r["empresa"].lower()
        if r["resultado"] in CIERRAN:
            cerradas.add(k)
        if r["canal"] == "llamada":
            llamadas.setdefault(k, []).append(r)
    personas = {p["place_id"]: p for p in leer(RAIZ / "campana" / "personalizacion.csv") if p.get("place_id")}

    lista = []
    for r in leer(RAIZ / "leads.csv"):
        k = r["place_id"] or r["empresa"].lower()
        vivos = [t for t in r["telefonos"].split(" | ") if t.strip() and "✗" not in t and "inválido" not in t]
        if not vivos or k in cerradas or r["estado_envio"] == "baja":
            continue
        if seg and ajustes.segmento_de_tipo(r["tipo"])[0] != seg:
            continue
        if a.ciudad and a.ciudad.lower() not in r["ciudad"].lower():
            continue
        hechas = llamadas.get(k, [])
        ultima = max((x["fecha"] for x in hechas), default="")
        if ultima and (hoy - date.fromisoformat(ultima)).days < 2:
            continue
        dias_email = (hoy - date.fromisoformat(r["fecha_envio"])).days if r["fecha_envio"] else None
        if r["estado_envio"].startswith("enviado") and dias_email in (1, 3, 4):
            grupo, motivo = 0, f"email {r['estado_envio'][-1]} hace {dias_email} d"
        elif any("✓" in t for t in vivos) and not any(x["resultado"] == "atendio" for x in hechas[-1:]):
            grupo, motivo = 1, "número confirmado"
        elif not hechas:
            grupo, motivo = 2, "sin llamar"
        else:
            grupo, motivo = 3, f"{len(hechas)} intentos, último {ultima}"
        lista.append((grupo, len(hechas), r["fecha"], r, vivos, motivo))

    lista.sort(key=lambda x: (x[0], x[1], [-ord(c) for c in x[2]]))
    if not lista:
        print("No hay empresas para llamar hoy con esos filtros.")
        return
    for n, (_, _, _, r, vivos, motivo) in enumerate(lista[:a.max], 1):
        p = personas.get(r["place_id"]) or {}
        quien = f" · {p['first_name']} ({p.get('cargo') or 's/cargo'})" if p.get("first_name") else ""
        print(f"{n:>2}. {r['empresa']} — {r['ciudad']} · {r['tipo']}{quien} · {motivo}")
        print("    " + " | ".join(vivos))
    print(f"\n{min(len(lista), a.max)} de {len(lista)} empresas con teléfono para llamar.")


if __name__ == "__main__":
    main()
