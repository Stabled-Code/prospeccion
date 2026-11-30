"""Única forma de escribir leads.csv: agrega empresas nuevas y actualiza las existentes.

Nunca deja el archivo a medio escribir: arma el resultado completo, guarda un respaldo y
reemplaza el archivo en un solo paso. Si algo falla, leads.csv queda como estaba.

Uso:
    uv run --with phonenumbers python herramientas/agregar_leads.py nuevos.json
    uv run --with phonenumbers python herramientas/agregar_leads.py analisis/candidatas.json --solo 1,3,5-8
    uv run --with phonenumbers python herramientas/agregar_leads.py --importar otro.csv
    uv run --with phonenumbers python herramientas/agregar_leads.py --revisar

nuevos.json: lista de objetos con las columnas de leads.csv, por ejemplo
    [{"empresa": "Madisa", "ciudad": "Santa Cruz de la Sierra", "place_id": "ChIJ...",
      "telefonos": "3 3532516 (maps)"}]
- Si el place_id (o, sin place_id, el nombre + ciudad) ya está: se actualiza la fila.
  `telefonos` se junta con los que había, el resto se completa solo si viene con valor.
- Si no está: se agrega como fila nueva (fecha de hoy y país Bolivia si no vienen).
- Las claves que empiezan con "_" (ej. `_info` de prospectar.py) se ignoran.
- `--solo` carga únicamente esas posiciones del archivo (1 es la primera).
- Tope: como máximo PROSPECCION_MAX_LEADS (20) empresas nuevas por día. Las que sobran no
  se cargan y se informan. --importar no tiene tope (es para recuperar datos).
"""
import argparse
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unicodedata
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).parent.parent
LEADS = RAIZ / "leads.csv"
sys.path.insert(0, str(Path(__file__).parent))
# Columnas retiradas: se quitan del archivo en la próxima escritura y se ignoran si vienen.
QUITADAS = {"validado_linkedin", "validado_web"}


def clave_nombre(empresa, ciudad):
    s = unicodedata.normalize("NFD", f"{empresa}|{ciudad}".lower())
    return "".join(c for c in s if c.isalnum() or c == "|")


def leer():
    texto = LEADS.read_text(encoding="utf-8-sig") if LEADS.exists() else ""
    filas = list(csv.reader(io.StringIO(texto)))
    if not filas:
        return None, [], [], []
    cab, datos, arregladas = filas[0], [], []
    for n, f in enumerate(filas[1:], start=2):
        if not any(c.strip() for c in f):
            continue
        if len(f) != len(cab):
            # Columnas de más vacías al final o de menos: se alinea sin perder datos.
            if len(f) > len(cab) and not any(c.strip() for c in f[len(cab):]):
                f = f[:len(cab)]
            elif len(f) > len(cab):
                f = f[:len(cab) - 1] + [" | ".join([f[len(cab) - 1]] + [c for c in f[len(cab):] if c.strip()])]
            else:
                f = f + [""] * (len(cab) - len(f))
            arregladas.append(n)
        datos.append(dict(zip(cab, f)))
    return [c for c in cab if c not in QUITADAS], datos, arregladas, [c for c in cab if c in QUITADAS]


def normalizar_tel(valor, pais):
    try:
        from telefonos import normalizar
    except ImportError:
        return valor
    return normalizar(valor, "AR" if pais.lower().startswith("arg") else "BO") if valor.strip() else ""


def escribir(cab, datos):
    datos.sort(key=lambda r: r.get("fecha", ""), reverse=True)  # nuevas arriba (estable)
    respaldo = RAIZ / "analisis" / f"leads.respaldo-{datetime.now():%Y%m%d-%H%M%S-%f}.csv"
    respaldo.parent.mkdir(exist_ok=True)
    shutil.copy2(LEADS, respaldo)
    fd, tmp = tempfile.mkstemp(dir=RAIZ, prefix=".leads-", suffix=".csv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cab, extrasaction="ignore")
            w.writeheader()
            w.writerows(datos)
        os.replace(tmp, LEADS)
    except PermissionError:
        os.unlink(tmp)
        sys.exit("No se pudo escribir leads.csv: está abierto en otro programa (Excel o Numbers). "
                 "Cerralo y repetí el comando. No se perdió nada.")
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return respaldo


def aplicar(cab, datos, entrantes, tope):
    hoy = date.today().isoformat()
    cupo = tope - sum(1 for r in datos if r.get("fecha") == hoy)
    omitidas = []
    por_id = {r["place_id"]: r for r in datos if r.get("place_id")}
    por_nombre = {clave_nombre(r["empresa"], r["ciudad"]): r for r in datos}
    nuevas = actualizadas = 0
    for e in entrantes:
        e = {k: v for k, v in e.items() if k not in QUITADAS and not k.startswith("_")}
        desconocidas = [k for k in e if k not in cab]
        if desconocidas:
            sys.exit(f"Columnas que no existen en leads.csv: {desconocidas}. Las válidas son: {', '.join(cab)}")
        if not e.get("empresa"):
            sys.exit(f"Falta 'empresa' en: {e}")
        e = {k: ("" if v is None else str(v)).strip() for k, v in e.items()}
        fila = por_id.get(e.get("place_id", "")) or por_nombre.get(clave_nombre(e["empresa"], e.get("ciudad", "")))
        if fila:
            for k, v in e.items():
                if not v or k in ("fecha", "place_id"):
                    continue
                if k == "notas":
                    if v not in fila["notas"]:
                        fila["notas"] = f"{fila['notas']} {v}".strip()
                elif k == "telefonos":
                    fila["telefonos"] = normalizar_tel(" | ".join(x for x in (fila["telefonos"], v) if x), fila.get("pais", ""))
                else:
                    fila[k] = v
            actualizadas += 1
        elif cupo <= 0:
            omitidas.append(e["empresa"])
        else:
            cupo -= 1
            fila = {c: "" for c in cab}
            fila.update(fecha=date.today().isoformat(), pais="Bolivia")
            fila.update({k: v for k, v in e.items() if v})
            fila["telefonos"] = normalizar_tel(fila.get("telefonos", ""), fila["pais"])
            datos.append(fila)
            if fila.get("place_id"):
                por_id[fila["place_id"]] = fila
            por_nombre[clave_nombre(fila["empresa"], fila["ciudad"])] = fila
            nuevas += 1
    return nuevas, actualizadas, omitidas


def main():
    ap = argparse.ArgumentParser(description="Agregar o actualizar empresas en leads.csv")
    ap.add_argument("json", nargs="?", help="archivo .json con la lista de empresas")
    ap.add_argument("--importar", metavar="CSV", help="sumar las filas de otro CSV con las mismas columnas")
    ap.add_argument("--solo", metavar="N", help="cargar solo esas posiciones del .json, ej. 1,3,5-8")
    ap.add_argument("--revisar", action="store_true", help="solo revisar y reparar el formato del archivo")
    a = ap.parse_args()

    cab, datos, arregladas, quitadas = leer()
    if cab is None:
        # leads.csv vacío o inexistente: se reconstruye con el encabezado del CSV a importar.
        if not a.importar:
            sys.exit("leads.csv está vacío. Para reconstruirlo: --importar <csv con las filas>.")
        with open(a.importar, encoding="utf-8-sig") as f:
            cab = [c for c in next(csv.reader(f)) if c not in QUITADAS]
        if not LEADS.exists():
            LEADS.write_text(",".join(cab) + "\n", encoding="utf-8")
    antes = len(datos)
    if a.revisar:
        entrantes = []
    elif a.importar:
        with open(a.importar, encoding="utf-8-sig") as f:
            entrantes = [{k: v for k, v in r.items() if k in cab and v} for r in csv.DictReader(f)]
    elif a.json:
        entrantes = json.loads(Path(a.json).read_text(encoding="utf-8-sig"))
        if isinstance(entrantes, dict):
            entrantes = [entrantes]
        if a.solo:
            elegidas = set()
            for parte in a.solo.replace(" ", "").split(","):
                desde, _, hasta = parte.partition("-")
                elegidas.update(range(int(desde), int(hasta or desde) + 1))
            fuera = [n for n in elegidas if not 1 <= n <= len(entrantes)]
            if fuera:
                sys.exit(f"--solo: no existen las posiciones {sorted(fuera)} (el archivo tiene {len(entrantes)}).")
            entrantes = [e for n, e in enumerate(entrantes, 1) if n in elegidas]
    else:
        ap.error("pasá un archivo .json, --importar <csv> o --revisar")

    tope = int(os.environ.get("PROSPECCION_MAX_LEADS", "20"))
    if a.importar:
        tope = 10 ** 6  # importar es para recuperar datos, no para prospectar
    nuevas, actualizadas, omitidas = aplicar(cab, datos, entrantes, tope)
    if omitidas:
        print(f"Tope de {tope} empresas nuevas por día alcanzado: no se cargaron {len(omitidas)}: "
              + ", ".join(omitidas))
    if not (nuevas or actualizadas or arregladas or quitadas):
        print(f"leads.csv: {antes} empresas, formato correcto. Nada para cambiar.")
        return
    respaldo = escribir(cab, datos)
    if quitadas:
        print(f"Columnas quitadas: {quitadas}")
    if arregladas:
        print(f"Filas reparadas (tenían columnas de más o de menos): líneas {arregladas}")
    print(f"leads.csv: {antes} → {len(datos)} empresas · nuevas: {nuevas} · actualizadas: {actualizadas}")
    print(f"Respaldo del archivo anterior: {respaldo.relative_to(RAIZ)}")
    print("Si lo tenés abierto en Excel o Numbers, cerralo y abrilo de nuevo para ver los cambios "
          "(las empresas nuevas quedan arriba).")


if __name__ == "__main__":
    main()
