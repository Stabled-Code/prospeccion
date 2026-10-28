"""Genera diagrama_flujo.svg y diagrama_flujo.html (flujo de prospección por carriles)."""
from pathlib import Path

W, LANE_H, LABEL_W = 1900, 150, 175
LANES = ["Usuario", "Claude Code", "Google Maps MCP", "LinkedIn MCP", "leads.csv", "Email (SMTP)", "Prospecto"]
H = LANE_H * len(LANES)
TOTAL_H = H + 70
BLUE, INK, TEXT, DIAMOND, TAG = "#1f3bd6", "#222", "#4a4a4a", "#c9c6e6", "#e3e4e8"
COL = [None, 310, 520, 730, 940, 1150, 1360, 1570, 1780]
ROW = [LANE_H * i + LANE_H // 2 for i in range(len(LANES))]

out = []


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text_block(cx, cy, lines, sub=None, size=15):
    n = len(lines) + (1 if sub else 0)
    y = cy - (n - 1) * 10 + 5
    for ln in lines:
        out.append(f'<text x="{cx}" y="{y}" font-size="{size}" fill="{TEXT}" text-anchor="middle">{esc(ln)}</text>')
        y += 20
    if sub:
        out.append(f'<text x="{cx}" y="{y - 2}" font-size="12.5" fill="#666" text-anchor="middle">{esc(sub)}</text>')


def box(cx, cy, lines, sub=None, w=180, h=80, dashed=False, pill=False):
    r = h / 2 if pill else 2
    dash = f' stroke="{INK}" stroke-width="1.2" stroke-dasharray="5 4"' if dashed else ""
    out.append(f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="{r}" '
               f'fill="#fff" filter="url(#sombra)"{dash}/>')
    text_block(cx, cy, lines, sub)


def diamond(cx, cy, lines, sub=None, w=190, h=100):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    out.append(f'<polygon points="{pts}" fill="{DIAMOND}"/>')
    text_block(cx, cy, lines, sub)


def line(pts, dotted=False, start=False):
    d = " ".join(f"{x},{y}" for x, y in pts)
    style = 'stroke-dasharray="2 3"' if dotted else ""
    ms = ' marker-start="url(#flecha-ini)"' if start else ""
    out.append(f'<polyline points="{d}" fill="none" stroke="{INK}" stroke-width="1" {style}'
               f' marker-end="url(#flecha)"{ms}/>')


def tag(cx, cy, label):
    w = len(label) * 7.6 + 14
    out.append(f'<rect x="{cx - w / 2}" y="{cy - 12}" width="{w}" height="24" fill="{TAG}"/>')
    out.append(f'<text x="{cx}" y="{cy + 5}" font-size="14" fill="#111" text-anchor="middle">{esc(label)}</text>')


ICONS = {
    "Usuario": f'<circle cx="0" cy="0" r="32" fill="none" stroke="{BLUE}" stroke-width="3"/>'
               f'<circle cx="0" cy="-8" r="11" fill="none" stroke="{BLUE}" stroke-width="3"/>'
               f'<path d="M-20,22 Q0,0 20,22" fill="none" stroke="{BLUE}" stroke-width="3"/>',
    "Claude Code": "".join(
        f'<line x1="0" y1="0" x2="0" y2="-30" stroke="#D97757" stroke-width="6" stroke-linecap="round" '
        f'transform="rotate({a})"/>' for a in range(0, 360, 45)),
    "Google Maps MCP": f'<path d="M0,32 C-8,18 -24,4 -24,-10 A24,24 0 1,1 24,-10 C24,4 8,18 0,32 Z" '
                       f'fill="none" stroke="{BLUE}" stroke-width="3"/>'
                       f'<circle cx="0" cy="-10" r="9" fill="{BLUE}"/>',
    "LinkedIn MCP": f'<rect x="-28" y="-28" width="56" height="56" rx="8" fill="{BLUE}"/>'
                    f'<text x="0" y="14" font-size="34" font-weight="700" fill="#fff" text-anchor="middle">in</text>',
    "leads.csv": f'<path d="M-22,-30 H10 L22,-18 V30 H-22 Z" fill="none" stroke="{BLUE}" stroke-width="3"/>'
                 + "".join(f'<line x1="-14" y1="{y}" x2="14" y2="{y}" stroke="{BLUE}" stroke-width="2"/>'
                           for y in (-8, 4, 16))
                 + f'<line x1="0" y1="-14" x2="0" y2="22" stroke="{BLUE}" stroke-width="2"/>',
    "Email (SMTP)": f'<rect x="-30" y="-20" width="60" height="40" rx="3" fill="none" stroke="{BLUE}" stroke-width="3"/>'
                    f'<path d="M-30,-20 L0,4 L30,-20" fill="none" stroke="{BLUE}" stroke-width="3"/>',
    "Prospecto": f'<path d="M-30,28 V-6 L-12,4 V-6 L6,4 V-24 H18 V28 Z" fill="none" stroke="{BLUE}" '
                 f'stroke-width="3" stroke-linejoin="round"/>'
                 f'<line x1="-34" y1="28" x2="34" y2="28" stroke="{BLUE}" stroke-width="3"/>',
}

# Carriles
for i, name in enumerate(LANES):
    top = i * LANE_H
    out.append(f'<g transform="translate({LABEL_W / 2},{top + 58})">{ICONS[name]}</g>')
    out.append(f'<text x="{LABEL_W / 2}" y="{top + 122}" font-size="17" font-weight="700" fill="#111" '
               f'text-anchor="middle">{esc(name)}</text>')
    if i:
        out.append(f'<line x1="0" y1="{top}" x2="{LABEL_W - 4}" y2="{top}" stroke="{INK}" stroke-width="3"/>')
        out.append(f'<line x1="{LABEL_W + 6}" y1="{top}" x2="{W}" y2="{top}" stroke="{INK}" stroke-width="3"/>')

# Fase 1: búsqueda en Maps
line([(310, 115), (310, 175)])
line([(310, 275), (310, 335)])
tag(310, 300, "máx. 30 consultas")
line([(400, 375), (520, 375), (520, 275)], dotted=True)
tag(520, 300, "place.id · nombre · ubicación")
box(310, 75, ["Pide una corrida"], "(rubro y cantidad)", pill=True)
diamond(310, 225, ["Arma consultas"], "(4 ciudades × términos)")
box(310, 375, ["search_places"], "(es · BO · locationBias)")
diamond(520, 225, ["Deduplica", "y filtra"], "(descarta minoristas)")

# Fase 2: revisión de leads.csv y LinkedIn
line([(615, 225), (635, 225)])
line([(730, 275), (730, 635)], dotted=True, start=True)
tag(730, 450, "revisa leads.csv")
line([(825, 225), (910, 225), (910, 485)])
tag(910, 450, "nuevas · máx. 25")
line([(1000, 485), (1000, 404)], dotted=True)
tag(1150, 390, "Captcha / login / rate limit → corta y avisa")
line([(1030, 525), (1055, 525)])
line([(1245, 525), (1270, 525)])
line([(1150, 575), (1150, 600), (1330, 600), (1330, 635)], dotted=True)
tag(1235, 600, "dudoso / no")
line([(1390, 565), (1390, 635)])
tag(1405, 600, "sí + contactos")
diamond(730, 225, ["¿Ya validada?"], "(si sí, se saltea)")
box(730, 675, ["Consulta empresas", "ya cargadas"])
box(940, 525, ["search_companies", "→ get_company_profile"])
diamond(1150, 525, ["¿Nombre y sede", "en Bolivia?"], "(sí / dudoso / no)")
box(1360, 525, ["Si es sí:", "search_people"], "(compras · comex · gerencia)")
box(1360, 675, ["Guarda fila nueva"], "(sin duplicar place_id)")

# Fase 3: reporte y envío (propuesto)
line([(1360, 715), (1360, 735), (1570, 735), (1570, 265)])
tag(1570, 450, "fin de la corrida")
line([(1570, 185), (1570, 115)])
tag(1570, 150, "top 5 · sí / dudoso / no")
line([(1660, 75), (1780, 75), (1780, 185)])
tag(1780, 150, "automático")
line([(1780, 265), (1780, 785)])
tag(1780, 750, "límite diario")
line([(1780, 865), (1780, 935)])
line([(1690, 825), (1180, 825), (1180, 715)], dotted=True)
tag(1450, 825, "ENVIADO / REBOTE")
line([(1690, 975), (1120, 975), (1120, 715)], dotted=True)
tag(1450, 975, "RESPONDE / PIDE BAJA")
box(1570, 225, ["Reporta la corrida"], "(consultas, nuevas, pendientes)")
box(1570, 75, ["Pide enviar", "la campaña"], pill=True, dashed=True)
box(1780, 225, ["Corre", "enviar_campana.py"], "(1 email por empresa)", dashed=True)
box(1780, 825, ["Envía por SMTP"], "(clave en almacén seguro)", dashed=True)
box(1780, 975, ["Recibe el email"], dashed=True)
box(1150, 675, ["Actualiza", "estado_envio"], "(y fecha_envio)", dashed=True)

# Leyenda
ly = H + 35
out.append(f'<line x1="0" y1="{H}" x2="{W}" y2="{H}" stroke="{INK}" stroke-width="3"/>')
out.append(f'<rect x="200" y="{ly - 14}" width="40" height="24" fill="#fff" filter="url(#sombra)"/>')
out.append(f'<text x="250" y="{ly + 3}" font-size="14" fill="#111">Ya funciona</text>')
out.append(f'<rect x="370" y="{ly - 14}" width="40" height="24" fill="#fff" stroke="{INK}" stroke-dasharray="5 4"/>')
out.append(f'<text x="420" y="{ly + 3}" font-size="14" fill="#111">Propuesto (SMTP todavía sin configurar)</text>')
line([(720, ly), (770, ly)])
out.append(f'<text x="780" y="{ly + 5}" font-size="14" fill="#111">Paso siguiente</text>')
line([(920, ly), (970, ly)], dotted=True)
out.append(f'<text x="980" y="{ly + 5}" font-size="14" fill="#111">Dato o respuesta que vuelve</text>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {TOTAL_H}" width="{W}" height="{TOTAL_H}"
 font-family="Inter, 'Helvetica Neue', Arial, sans-serif">
<defs>
  <marker id="flecha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M1,1 L9,5 L1,9" fill="none" stroke="{INK}" stroke-width="1.3"/></marker>
  <marker id="flecha-ini" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M9,1 L1,5 L9,9" fill="none" stroke="{INK}" stroke-width="1.3"/></marker>
  <filter id="sombra" x="-10%" y="-10%" width="120%" height="130%">
    <feDropShadow dx="0" dy="1" stdDeviation="1.5" flood-opacity="0.12"/></filter>
</defs>
<rect width="{W}" height="{TOTAL_H}" fill="#f6f6f7"/>
{chr(10).join(out)}
</svg>'''

here = Path(__file__).parent
(here / "diagrama_flujo.svg").write_text(svg, encoding="utf-8")
(here / "diagrama_flujo.html").write_text(
    f'<!doctype html><meta charset="utf-8"><title>Flujo de prospección</title>'
    f'<body style="margin:0;background:#111">{svg}</body>', encoding="utf-8")
print("ok")
