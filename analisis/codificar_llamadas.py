"""Codifica el registro de llamadas de un BDR en valores cuantitativos para medir
la calidad de los leads de Apollo.

Uso:
    python3 -I analisis/codificar_llamadas.py "<registro.csv>"

Genera, junto a este script:
    llamadas_codificadas.csv  una fila por llamada, con las columnas originales + códigos
    leads_resumen.csv         una fila por lead (nombre + empresa), mejor resultado logrado
y muestra un resumen en pantalla.

Códigos por llamada:
    subtipo        detalle del resultado; "No answer" se separa según las notas en
                   suena_sin_respuesta, no_disponible, rechazada, sin_tono, mala_conexion,
                   numero_dudoso, whatsapp, sin_nota u otro
    nivel_embudo   0 número inválido · 1 sin tono / se corta · 2 suena o no disponible ·
                   3 buzón, ocupado o rechazada · 4 gatekeeper · 5 conectado · 6 conectado positivo
    linea_activa   1 el número existe y suena · 0 no existe / sin tono · vacío = no se sabe
    numero_correcto 1 llega a la empresa buscada · 0 número equivocado · vacío = no se sabe
    contacto_humano 1 habló con alguien · 0 no
    fuente_numero  apollo (por defecto) · manual (las notas dicen que lo consiguió él)
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).parent

# Orden importa: la primera regla que coincide gana.
REGLAS_NO_ANSWER = [
    ("numero_dudoso", r"not sure if|had an incorrect number"),
    ("whatsapp", r"whats ?app|whatsap"),
    ("mala_conexion", r"bad connection"),
    ("rechazada", r"cut (me )?off (before|without) picking|probably busy|cut me off"),
    ("sin_tono", r"cut off (before )?dial|cut off while dial|not even (a )?dial|no tone|"
                 r"before dialing tone|no phone works"),
    ("no_disponible", r"not available|no se encuentra disponible|an?s?wer machine|asnwer machine|"
                      r"automatic transcript|casilla"),
    ("suena_sin_respuesta", r"wait|dial tone|song|music|never picks|did ?n[o']?t pick|didnt pick|"
                            r"no a(n)?s(n)?wer|nobody answered|tried \d+ different|connected but no response|"
                            r"was not there|did ?n[o']?t answer|number is correct"),
]

BASE = {  # resultado: (subtipo, nivel, linea_activa, numero_correcto, contacto_humano)
    "bad/wrong number": ("numero_equivocado", 0, "", 0, 0),
    "not in service": ("fuera_de_servicio", 0, 0, 0, 0),
    "busy": ("ocupado", 3, 1, "", 0),
    "left voicemail": ("buzon_de_voz", 3, 1, "", 0),
    "gatekeeper": ("gatekeeper", 4, 1, 1, 1),
    "connected: neutral": ("conectado_neutral", 5, 1, 1, 1),
    "connected: negative": ("conectado_negativo", 5, 1, 1, 1),
    "connected: positive": ("conectado_positivo", 6, 1, 1, 1),
}
NO_ANSWER = {  # subtipo: (nivel, linea_activa)
    "rechazada": (3, 1),
    "sin_tono": (1, 0),
    "no_disponible": (2, 1),
    "suena_sin_respuesta": (2, 1),
    "mala_conexion": (2, 1),
    "numero_dudoso": (2, ""),
    "whatsapp": (2, ""),
    "sin_nota": (2, ""),
    "otro": (2, ""),
}
MANUAL = re.compile(r"myself|on my own|from the web|gemini|research(ed)? the correct|conseguí|"
                    r"little to no help from apollo|got the correct one|had to research", re.I)


def leer(ruta):
    filas = list(csv.reader(open(ruta, encoding="utf-8-sig")))
    i = next(n for n, f in enumerate(filas) if "Result" in f)
    enc = filas[i]
    desde = enc.index("Fecha")
    columnas = enc[desde:]
    datos = []
    for f in filas[i + 1:]:
        f = f[desde:desde + len(columnas)]
        if f and f[columnas.index("Result")].strip():
            datos.append(dict(zip(columnas, (c.strip() for c in f))))
    return columnas, datos


def codificar(d):
    res = d["Result"].lower()
    notas = " ".join(d.get(k, "") for k in ("Notes", "Suggestion/Strategy", "Other data", "Contact info"))
    if res == "no answer":
        nota = d["Notes"].lower()
        subtipo = "sin_nota" if not nota else next(
            (s for s, rx in REGLAS_NO_ANSWER if re.search(rx, nota)), "otro")
        nivel, linea = NO_ANSWER[subtipo]
        cod = (subtipo, nivel, linea, "", 0)
    else:
        cod = BASE.get(res, ("sin_clasificar", "", "", "", ""))
    subtipo, nivel, linea, correcto, humano = cod
    return {
        "subtipo": subtipo, "nivel_embudo": nivel, "linea_activa": linea,
        "numero_correcto": correcto, "contacto_humano": humano,
        "fuente_numero": "manual" if MANUAL.search(notas) else "apollo",
        "reunion": 1 if "got the meeting" in d.get("Current progress", "").lower() else 0,
    }


def puntuar(leads):
    """puntaje 0-100 = mejor nivel del embudo / 6 (reunión = 100); percentil = rango
    percentual con empates promediados; cuartil Q1 (peor) a Q4 (mejor)."""
    for l in leads:
        nivel = l["mejor_nivel"] if l["mejor_nivel"] != "" else 0
        l["puntaje"] = 100 if l["reunion"] == 1 else round(nivel / 6 * 100)
    valores = [l["puntaje"] for l in leads]
    n = len(valores)
    for l in leads:
        menores = sum(v < l["puntaje"] for v in valores)
        iguales = sum(v == l["puntaje"] for v in valores)
        l["percentil"] = round((menores + iguales / 2) / n * 100)
        l["cuartil"] = f"Q{min(int(l['percentil'] // 25) + 1, 4)}"


def cuantil(valores, q):
    v = sorted(valores)
    pos = (len(v) - 1) * q
    i = int(pos)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (pos - i)


def resumen_percentiles(leads):
    puntajes = [l["puntaje"] for l in leads]
    print("\nPercentiles del puntaje de calidad (0-100):")
    print("  " + "  ".join(f"P{int(q * 100)}={cuantil(puntajes, q):.0f}"
                           for q in (0.1, 0.25, 0.5, 0.75, 0.9)))
    print(f"\n  {'cuartil':8}{'leads':>6}{'puntaje':>10}{'llamadas':>10}{'contacto':>10}"
          f"{'reunión':>9}{'nro. malo':>11}  sectores más frecuentes")
    for c in ("Q1", "Q2", "Q3", "Q4"):
        L = [l for l in leads if l["cuartil"] == c]
        if not L:
            print(f"  {c:8}{0:>6}  (vacío: los empates de puntaje cayeron en otro cuartil)")
            continue
        lo, hi = min(l["puntaje"] for l in L), max(l["puntaje"] for l in L)
        malos = sum(l["numero_correcto"] == 0 and l["contacto_humano"] != 1 for l in L)
        sectores = ", ".join(s for s, _ in Counter(l["sector"].lower() for l in L if l["sector"]).most_common(3))
        print(f"  {c:8}{len(L):>6}{f'{lo}-{hi}':>10}{sum(l['llamadas'] for l in L) / len(L):>10.1f}"
              f"{100 * sum(l['contacto_humano'] == 1 for l in L) / len(L):>9.0f}%"
              f"{100 * sum(l['reunion'] == 1 for l in L) / len(L):>8.0f}%"
              f"{100 * malos / len(L):>10.0f}%  {sectores}")


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "0/0"


def main():
    columnas, datos = leer(sys.argv[1])
    nuevas = ["subtipo", "nivel_embudo", "linea_activa", "numero_correcto", "contacto_humano",
              "fuente_numero", "reunion", "intento_n"]
    intentos = Counter()
    for d in datos:
        d.update(codificar(d))
        clave = (d["Name"].lower(), d["Company"].lower())
        intentos[clave] += 1
        d["intento_n"] = intentos[clave]

    with open(AQUI / "llamadas_codificadas.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas + nuevas)
        w.writeheader()
        w.writerows(datos)

    por_lead = defaultdict(list)
    for d in datos:
        por_lead[(d["Name"], d["Company"])].append(d)
    leads = []
    for (nombre, empresa), ds in por_lead.items():
        def maximo(col):
            vals = [d[col] for d in ds if d[col] != ""]
            return max(vals) if vals else ""
        leads.append({
            "nombre": nombre, "empresa": empresa, "tipo": ds[0]["Import/Export"],
            "llamadas": len(ds), "primera": ds[0]["Fecha"], "ultima": ds[-1]["Fecha"],
            "mejor_nivel": maximo("nivel_embudo"),
            "linea_activa": maximo("linea_activa"),
            "numero_correcto": 1 if any(d["numero_correcto"] == 1 for d in ds) else
                               (0 if any(d["numero_correcto"] == 0 for d in ds) else ""),
            "contacto_humano": maximo("contacto_humano"),
            "reunion": maximo("reunion"),
            "fuente_numero": "manual" if any(d["fuente_numero"] == "manual" for d in ds) else "apollo",
            "ultimo_resultado": ds[-1]["subtipo"],
            "sector": ds[0]["Industry/Sector"],
        })
    puntuar(leads)
    with open(AQUI / "leads_resumen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(leads[0]))
        w.writeheader()
        w.writerows(leads)

    # Resumen
    n = len(datos)
    print(f"Llamadas: {n} · leads: {len(leads)}\n")
    print("Subtipos de 'No answer':")
    for s, c in Counter(d["subtipo"] for d in datos if d["Result"].lower() == "no answer").most_common():
        print(f"  {s:22} {c}")
    otros = [d["Notes"] for d in datos if d["subtipo"] in ("otro", "sin_clasificar")]
    if otros:
        print("  Sin regla (revisar):", *otros, sep="\n    ")
    print("\nPor llamada:")
    print("  nivel_embudo:", dict(sorted(Counter(d["nivel_embudo"] for d in datos).items(), key=lambda x: str(x[0]))))
    print("  contacto humano:", pct(sum(d["contacto_humano"] == 1 for d in datos), n))
    for fuente in ("apollo", "manual"):
        L = [l for l in leads if l["fuente_numero"] == fuente]
        if not L:
            continue
        conocidas = [l for l in L if l["linea_activa"] != ""]
        correctos = [l for l in L if l["numero_correcto"] != ""]
        print(f"\nLeads con número de {fuente}: {len(L)}")
        print("  línea activa (entre los que se sabe):", pct(sum(l["linea_activa"] == 1 for l in conocidas), len(conocidas)))
        print("  número correcto (entre los que se sabe):", pct(sum(l["numero_correcto"] == 1 for l in correctos), len(correctos)))
        print("  número equivocado o fuera de servicio:", pct(sum(l["numero_correcto"] == 0 and l["contacto_humano"] != 1 for l in L), len(L)))
        print("  llegó a hablar con alguien:", pct(sum(l["contacto_humano"] == 1 for l in L), len(L)))
        print("  conectado positivo:", pct(sum(l["mejor_nivel"] == 6 for l in L), len(L)))
        print("  reunión:", pct(sum(l["reunion"] == 1 for l in L), len(L)))
        print("  llamadas promedio por lead:", f"{sum(l['llamadas'] for l in L) / len(L):.1f}")
        print("  mejor nivel:", dict(sorted(Counter(l["mejor_nivel"] for l in L).items(), key=lambda x: str(x[0]))))
    resumen_percentiles(leads)


if __name__ == "__main__":
    main()
