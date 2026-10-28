"""Genera arquitectura_vercel.svg / .html: componentes del monolito en Vercel."""
from pathlib import Path

W, H = 1900, 1230
INK, TEXT, TAG, BLUE = "#222", "#4a4a4a", "#e3e4e8", "#1f3bd6"
INTERNO, HUNTER = "#e9e8f7", "#fff1e6"
out = []


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def texto(cx, cy, lineas, sub=None, size=15, peso=400):
    n = len(lineas) + (1 if sub else 0)
    y = cy - (n - 1) * 10 + 5
    for ln in lineas:
        out.append(f'<text x="{cx}" y="{y}" font-size="{size}" font-weight="{peso}" fill="{TEXT}" '
                   f'text-anchor="middle">{esc(ln)}</text>')
        y += 20
    if sub:
        out.append(f'<text x="{cx}" y="{y - 2}" font-size="12.5" fill="#666" text-anchor="middle">{esc(sub)}</text>')


def caja(cx, cy, lineas, sub=None, w=300, h=64, fill="#fff", dashed=False, pill=False, peso=400):
    r = h / 2 if pill else 3
    borde = f' stroke="{INK}" stroke-width="1.2" stroke-dasharray="5 4"' if dashed else ""
    out.append(f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
               f'filter="url(#sombra)"{borde}/>')
    texto(cx, cy, lineas, sub, peso=peso)


def linea(pts, punteada=False, doble=False):
    d = " ".join(f"{x},{y}" for x, y in pts)
    estilo = 'stroke-dasharray="2 3"' if punteada else ""
    ini = ' marker-start="url(#flecha-ini)"' if doble else ""
    out.append(f'<polyline points="{d}" fill="none" stroke="{INK}" stroke-width="1" {estilo} '
               f'marker-end="url(#flecha)"{ini}/>')


def etiqueta(cx, cy, s):
    w = len(s) * 7.3 + 14
    out.append(f'<rect x="{cx - w / 2}" y="{cy - 12}" width="{w}" height="24" fill="{TAG}"/>')
    out.append(f'<text x="{cx}" y="{cy + 5}" font-size="13.5" fill="#111" text-anchor="middle">{esc(s)}</text>')


# Contenedor del monolito
out.append(f'<rect x="380" y="60" width="920" height="1060" rx="10" fill="#fbfbfd" stroke="{BLUE}" stroke-width="2"/>')
out.append(f'<text x="400" y="92" font-size="18" font-weight="700" fill="{BLUE}">'
           f'Monolito Next.js · TypeScript · Vercel</text>')

# Fila A: interfaz; fila B: plataforma
caja(840, 150, ["Interfaz web (GUI)"], "Búsqueda · Empresas · Contactos · Campañas · Métricas · Config",
     w=740, fill=INTERNO, peso=600)
caja(560, 270, ["Login y equipos"], "(Auth.js · usuarios, roles)", w=240, fill=INTERNO)
caja(840, 270, ["Cola de trabajos"], "(Vercel Cron + tabla jobs)", w=240, fill=INTERNO)
caja(1120, 270, ["Topes de créditos"], "(por equipo y por día)", w=240, fill=INTERNO)
linea([(840, 182), (840, 238)])
linea([(680, 270), (720, 270)], doble=True)
linea([(1000, 270), (960, 270)], doble=True)

# Pipeline
PASOS = [
    ("1. Buscar empresas", "(ciudad × rubro, deduplica por place_id)"),
    ("2. Validar empresa y dominio", "(dominio sale de la web de Maps)"),
    ("3. Leer la web y extraer contactos", "(fetch del HTML + LLM extrae datos)"),
    ("4. Buscar personas por cargo", "(compras, comex, gerencia)"),
    ("5. Verificar emails", "(descarta inválidos antes de enviar)"),
    ("6. Puntaje y guardado", "(score del lead, sin duplicar)"),
    ("7. Campaña de email", "(límite diario, baja automática)"),
]
EXTERNOS = [
    (["Google Places API (New)"], "Text Search: nombre, dirección, teléfono, web", "#fff"),
    (["Hunter · Company Enrichment"], "companies/find?domain=", HUNTER),
    (["OpenRouter (LLM)"], "modelo chico para extracción", "#fff"),
    (["Hunter · Domain Search", "/ Email Finder"], None, HUNTER),
    (["Hunter · Email Verifier"], "valid · accept_all · invalid", HUNTER),
    (["Postgres (Neon)"], "vía Vercel Marketplace", "#fff"),
    (["SMTP del usuario", "o Resend"], None, "#fff"),
]
COSTOS = ["$35 / 1000 · 1000 gratis/mes", "costo a confirmar", "~US$0,01 por web (estimado)",
          "1 crédito si encuentra", "0,5 crédito por email", "todas las tablas", "envío + baja"]
linea([(840, 302), (840, 368)])
for i, ((titulo, sub), (ext, ext_sub, color), costo) in enumerate(zip(PASOS, EXTERNOS, COSTOS)):
    y = 400 + i * 100
    caja(840, y, [titulo], sub, w=380, fill=INTERNO)
    if i < len(PASOS) - 1:
        linea([(840, y + 32), (840, y + 68)])
    caja(1600, y, ext, ext_sub, w=330, h=70, fill=color)
    linea([(1030, y), (1435, y)], punteada=(i == 5), doble=(i == 5))
    etiqueta(1165, y, costo)

# Prospecto
linea([(1600, 1035), (1600, 1110)])
caja(1600, 1145, ["Prospecto recibe el email"], w=330, h=56, pill=True)

# Izquierda: usuarios y LinkedIn fuera del monolito
caja(190, 150, ["Equipo de BDRs"], "(navegador)", w=240, pill=True)
linea([(310, 150), (468, 150)])
caja(190, 700, ["LinkedIn MCP"], "(Chrome + sesión personal)", w=240, h=80, dashed=True)
out.append(f'<line x1="80" y1="668" x2="300" y2="732" stroke="#c0392b" stroke-width="2"/>')
linea([(310, 700), (648, 700)], punteada=True)
etiqueta(520, 700, "reemplazado por Hunter")
texto(190, 790, ["Fuera del monolito: no corre", "en funciones serverless"], size=13)

# Leyenda
ly = 1190
for x, color, txt, dash in ((400, INTERNO, "Dentro del monolito", False), (620, HUNTER, "Hunter API", False),
                           (790, "#fff", "Servicio externo", False), (980, "#fff", "Queda afuera", True)):
    borde = f' stroke="{INK}" stroke-dasharray="5 4"' if dash else ""
    out.append(f'<rect x="{x}" y="{ly - 12}" width="34" height="22" fill="{color}" filter="url(#sombra)"{borde}/>')
    out.append(f'<text x="{x + 44}" y="{ly + 4}" font-size="14" fill="#111">{txt}</text>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"
 font-family="Inter, 'Helvetica Neue', Arial, sans-serif">
<defs>
  <marker id="flecha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M1,1 L9,5 L1,9" fill="none" stroke="{INK}" stroke-width="1.3"/></marker>
  <marker id="flecha-ini" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M9,1 L1,5 L9,9" fill="none" stroke="{INK}" stroke-width="1.3"/></marker>
  <filter id="sombra" x="-10%" y="-10%" width="120%" height="130%">
    <feDropShadow dx="0" dy="1" stdDeviation="1.5" flood-opacity="0.12"/></filter>
</defs>
<rect width="{W}" height="{H}" fill="#f6f6f7"/>
{chr(10).join(out)}
</svg>'''

aqui = Path(__file__).parent
(aqui / "arquitectura_vercel.svg").write_text(svg, encoding="utf-8")
(aqui / "arquitectura_vercel.html").write_text(
    f'<!doctype html><meta charset="utf-8"><title>Arquitectura</title><body style="margin:0">{svg}</body>',
    encoding="utf-8")
print("ok")
