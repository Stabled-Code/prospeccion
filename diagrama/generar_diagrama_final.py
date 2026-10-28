"""Genera diagrama_final.svg y diagrama_final.html.

Diagrama de la herramienta completa, con la etapa de validación de emails
(Enrich.so) y la de teléfonos (web y Maps) ya integradas. Siete etapas, de izquierda a derecha, y las reglas que
gobiernan cada una. Misma paleta y mismos helpers que generar_diagrama.py.
"""
from pathlib import Path

W = 2480
COL = [190, 490, 790, 1090, 1390, 1690, 1990, 2290]  # centros de cada etapa
HDR = 130          # alto de la banda de títulos
R_STEP, R_TOOL, R_GATE, R_DATA = 250, 385, 520, 660
TOTAL_H = 860

BLUE = "#1f3bd6"
INK = "#222"
TEXT = "#4a4a4a"
DIAMOND = "#c9c6e6"
TAG = "#e3e4e8"
NUEVO = "#eef1ff"

out = []


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text_block(cx, cy, lines, sub=None, size=14.5):
    n = len(lines) + (1 if sub else 0)
    y = cy - (n - 1) * 10 + 5
    for ln in lines:
        out.append(f'<text x="{cx}" y="{y}" font-size="{size}" fill="{TEXT}" '
                   f'text-anchor="middle">{esc(ln)}</text>')
        y += 19
    if sub:
        out.append(f'<text x="{cx}" y="{y - 1}" font-size="12" fill="#666" '
                   f'text-anchor="middle">{esc(sub)}</text>')


def box(cx, cy, lines, sub=None, w=250, h=86, dashed=False, tint=None, extra=None):
    dash = f' stroke="{INK}" stroke-width="1.2" stroke-dasharray="5 4"' if dashed else ""
    fill = tint or "#fff"
    out.append(f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="3" '
               f'fill="{fill}" filter="url(#sombra)"{dash}/>')
    text_block(cx, cy, lines, sub)
    if extra:
        tag(cx, cy + h / 2 + 16, extra)


def diamond(cx, cy, lines, sub=None, w=250, h=118):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    out.append(f'<polygon points="{pts}" fill="{DIAMOND}"/>')
    text_block(cx, cy, lines, sub)


def line(pts, dotted=False, start=False):
    d = " ".join(f"{x},{y}" for x, y in pts)
    style = 'stroke-dasharray="2 3"' if dotted else ""
    ms = ' marker-start="url(#flecha-ini)"' if start else ""
    out.append(f'<polyline points="{d}" fill="none" stroke="{INK}" stroke-width="1.1" '
               f'{style} marker-end="url(#flecha)"{ms}/>')


def tag(cx, cy, label, w=None):
    w = w or len(label) * 7.2 + 16
    out.append(f'<rect x="{cx - w / 2}" y="{cy - 12}" width="{w}" height="23" fill="{TAG}"/>')
    out.append(f'<text x="{cx}" y="{cy + 5}" font-size="13" fill="#111" '
               f'text-anchor="middle">{esc(label)}</text>')


# ------------------------------------------------ bandas de etapa
ETAPAS = [
    ("1", "Descubrir", "Google Maps MCP"),
    ("2", "Validar la empresa", "LinkedIn MCP"),
    ("3", "Buscar la persona", "LinkedIn + web"),
    ("4", "Validar el email", "Enrich.so"),
    ("5", "Buscar teléfonos", "web · Google Maps  · NUEVO"),
    ("6", "Acumular", "leads.csv"),
    ("7", "Personalizar y enviar", "campana/"),
    ("8", "Agendar la reunión", "Google Calendar  · NUEVO"),
]
for (num, titulo, herramienta), cx in zip(ETAPAS, COL):
    nuevo = "NUEVO" in herramienta
    fondo = NUEVO if nuevo else "#f0f0f2"
    out.append(f'<rect x="{cx - 140}" y="18" width="280" height="94" rx="4" fill="{fondo}"/>')
    out.append(f'<circle cx="{cx - 108}" cy="45" r="14" fill="{BLUE}"/>')
    out.append(f'<text x="{cx - 108}" y="50" font-size="15" font-weight="700" fill="#fff" '
               f'text-anchor="middle">{num}</text>')
    out.append(f'<text x="{cx + 12}" y="50" font-size="15.5" font-weight="700" fill="#111" '
               f'text-anchor="middle">{esc(titulo)}</text>')
    out.append(f'<text x="{cx}" y="97" font-size="12.5" fill="#555" '
               f'text-anchor="middle">{esc(herramienta)}</text>')

# ------------------------------------------------ 1. Descubrir
# el conector se dibuja antes de la caja: asi la etiqueta (que sale de la caja)
# queda encima de la linea y no se le cruza el texto
line([(COL[0], R_STEP + 55), (COL[0], R_TOOL - 43)])
box(COL[0], R_STEP, ["4 ciudades × términos", "de cada rubro"],
    "es · BO · locationBias", extra="máx. 30 consultas + 1 por lead")
box(COL[0], R_TOOL, ["search_places"], "devuelve sólo place.id", w=190)
line([(COL[0], R_TOOL + 43), (COL[0], R_GATE - 59)])
box(COL[0], R_GATE, ["Se descartan", "ferreterías, minoristas,", "cerrajerías"],
    "salvo que el nombre diga que fabrican")

# ------------------------------------------------ 2. Validar la empresa
line([(COL[0] + 125, R_GATE), (COL[1] - 125, R_GATE)])
box(COL[1], R_STEP, ["search_companies", "→ get_company_profile"],
    "por nombre exacto, sin «Bolivia»")
line([(COL[1], R_STEP + 55), (COL[1], R_GATE - 59)], dotted=True)
tag(COL[1], R_TOOL, "se saltea si ya está en leads.csv")
diamond(COL[1], R_GATE, ["¿nombre y sede", "coinciden con Bolivia?"],
        "si no coinciden, no carga nada")
line([(COL[1], R_GATE + 59), (COL[1], R_DATA - 43)])
box(COL[1], R_DATA, ["Escribe linkedin_url,", "tamaño y sector"],
    "solo si coincide", w=250, dashed=True)

# ------------------------------------------------ 3. Buscar la persona
line([(COL[1] + 125, R_STEP), (COL[2] - 125, R_STEP)])
box(COL[2], R_STEP, ["search_people", "con current_company"],
    "compras · comex · gerencia")
line([(COL[2], R_STEP + 55), (COL[2], R_TOOL - 43)])
box(COL[2], R_TOOL, ["Lee la web", "(home y /contacto)"],
    "carga lo que esté publicado", extra="máx. 25 empresas por corrida")

# ------------------------------------------------ 4. Validar el email  (NUEVO)
line([(COL[2] + 125, R_STEP), (COL[3] - 125, R_STEP)])
box(COL[3], R_STEP, ["herramientas/enrich.py", "email_de_persona()"],
    "patrones 1 cr · finder 10 cr")
line([(COL[3], R_STEP + 55), (COL[3], R_TOOL - 43)], dotted=True)
diamond(COL[3], R_TOOL, ["¿el dominio", "es catch-all?"], "acepta cualquier dirección", h=104)
tag(COL[3], R_TOOL + 66, "sí → no se carga ningún email")
line([(COL[3], R_TOOL + 52), (COL[3], R_GATE - 43)])
box(COL[3], R_GATE, ["Sólo se escribe lo que", "dio «valid»"],
    "invalid / risky → vacío")
line([(COL[3], R_GATE + 43), (COL[3], R_DATA - 43)])
box(COL[3], R_DATA, ["Email verificado"], "cobra 0 si no encuentra", w=200, dashed=True)

# ------------------------------------------------ 5. Buscar teléfonos  (NUEVO)
line([(COL[3] + 125, R_STEP), (COL[4] - 125, R_STEP)])
box(COL[4], R_STEP, ["Cascada de teléfonos", "web → Maps → Facebook"],
    "Facebook lo carga el BDR · LinkedIn último", tint=NUEVO)
line([(COL[4], R_STEP + 43), (COL[4], R_TOOL - 43)])
box(COL[4], R_TOOL, ["Maps: consulta puntual", "«<empresa> <ciudad> teléfono»"],
    "mismo place_id · gratis hasta 10k/mes", tint=NUEVO, extra="26/10: 73 de 78 con teléfono")
line([(COL[4], R_TOOL + 59), (COL[4], R_GATE - 43)])
box(COL[4], R_GATE, ["herramientas/telefonos.py"],
    "normaliza · junta duplicados · fijo/móvil")
line([(COL[4], R_GATE + 43), (COL[4], R_DATA - 43)])
box(COL[4], R_DATA, ["telefonos: lista", "con fuente de cada número"],
    "✓ / ✗ según el resultado de la llamada", w=250, dashed=True)

# ------------------------------------------------ 6. Acumular
line([(COL[4] + 125, R_GATE), (COL[5] - 125, R_GATE)])
# el conector va antes de la caja: la etiqueta sale de la caja y tiene que quedar
# encima de la linea, si no se le cruza el texto
line([(COL[5], R_STEP + 55), (COL[5], R_TOOL - 43)])
box(COL[5], R_STEP, ["Agrega filas a", "leads.csv"],
    "sin duplicar place_id", extra="ordenar_leads.py: nuevas arriba")
box(COL[5], R_TOOL, ["18 columnas"], "lo que falta queda vacío")
line([(COL[5], R_TOOL + 43), (COL[5], R_GATE - 59)])
box(COL[5], R_GATE, ["Nunca se inventa", "dirección, teléfono", "ni web"],
    "si viene de otra fuente, se declara")
line([(COL[5], R_GATE + 43), (COL[5], R_DATA - 43)])
box(COL[5], R_DATA, ["Guarda el resultado", "en leads.csv"],
    "columnas de LinkedIn y de campaña", w=250, dashed=True)

# ------------------------------------------------ 7. Personalizar y enviar
line([(COL[5] + 125, R_STEP), (COL[6] - 125, R_STEP)])
box(COL[6], R_STEP, ["personalizacion.csv"], "empresa, cargo, productos, señal")
line([(COL[6], R_STEP + 55), (COL[6], R_TOOL - 43)])
box(COL[6], R_TOOL, ["Secuencia de 3 emails", "y mensajes de LinkedIn"],
    "LinkedIn al día siguiente de cada email")
line([(COL[6], R_TOOL + 43), (COL[6], R_GATE - 59)])
diamond(COL[6], R_GATE, ["¿el usuario aprobó", "ese mensaje?"],
        "LinkedIn: semiautomático")
line([(COL[6], R_GATE + 59), (COL[6], R_DATA - 43)])
box(COL[6], R_DATA, ["Envía por SMTP", "y registra el estado"],
    "estado_envio · estado_linkedin", w=250, dashed=True)

# ------------------------------------------------ retornos (datos que vuelven)
line([(COL[6], R_DATA + 43), (COL[6], 730), (COL[5], 730), (COL[5], R_DATA + 43)],
     dotted=True)
tag(COL[5] + 220, 730, "ENVIADO / REBOTE / RESPONDE → estado_envio")
line([(COL[1], R_DATA + 43), (COL[1], 785), (COL[5], 785), (COL[5], R_DATA + 43)],
     dotted=True)
tag(COL[3] + 10, 785, "linkedin_url · tamaño · sector")

# ------------------------------------------------ 8. Agendar la reunión  (NUEVO)
line([(COL[6] + 125, R_STEP), (COL[7] - 125, R_STEP)])
box(COL[7], R_STEP, ["El BDR pide", "«agendá con X el jueves 10»"],
    "o pregunta los horarios libres", tint=NUEVO)
line([(COL[7], R_STEP + 43), (COL[7], R_TOOL - 43)])
box(COL[7], R_TOOL, ["campana/agenda.py"], "revisa libre/ocupado · arma evento con Meet", tint=NUEVO)
line([(COL[7], R_TOOL + 43), (COL[7], R_GATE - 59)])
diamond(COL[7], R_GATE, ["¿el BDR confirmó?"], "la invitación es un envío externo")
line([(COL[7], R_GATE + 59), (COL[7], R_DATA - 43)])
box(COL[7], R_DATA, ["Invitación con Meet", "+ «reunion» en actividad"],
    "atribuida al contacto que la logró", w=250, dashed=True)

# ------------------------------------------------ leyenda
out.append(f'<line x1="0" y1="820" x2="{W}" y2="820" stroke="{INK}" stroke-width="2.5"/>')
ly = 840
out.append(f'<rect x="140" y="{ly - 13}" width="34" height="22" fill="{NUEVO}"/>')
out.append(f'<text x="184" y="{ly + 3}" font-size="13.5" fill="#111">Etapa nueva '
           f'(teléfonos por Maps y agenda, 26/10)</text>')
out.append(f'<rect x="520" y="{ly - 13}" width="34" height="22" fill="#fff" '
           f'filter="url(#sombra)"/>')
out.append(f'<text x="564" y="{ly + 3}" font-size="13.5" fill="#111">Paso que hace el agente</text>')
out.append(f'<polygon points="880,{ly - 11} 898,{ly - 2} 880,{ly + 7} 862,{ly - 2}" '
           f'fill="{DIAMOND}"/>')
out.append(f'<text x="908" y="{ly + 3}" font-size="13.5" fill="#111">Decisión</text>')
out.append(f'<rect x="1030" y="{ly - 13}" width="34" height="22" fill="#fff" '
           f'stroke="{INK}" stroke-dasharray="5 4"/>')
out.append(f'<text x="1074" y="{ly + 3}" font-size="13.5" fill="#111">Dato que se guarda</text>')
line([(1290, ly - 2), (1330, ly - 2)])
out.append(f'<text x="1340" y="{ly + 3}" font-size="13.5" fill="#111">Paso siguiente</text>')
line([(1500, ly - 2), (1540, ly - 2)], dotted=True)
out.append(f'<text x="1550" y="{ly + 3}" font-size="13.5" fill="#111">Respuesta que vuelve</text>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {TOTAL_H}" width="{W}"
 height="{TOTAL_H}" font-family="Inter, 'Helvetica Neue', Arial, sans-serif">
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

aqui = Path(__file__).parent
(aqui / "diagrama_final.svg").write_text(svg, encoding="utf-8")
(aqui / "diagrama_final.html").write_text(
    f'<!doctype html><meta charset="utf-8"><title>Herramienta de prospección</title>'
    f'<body style="margin:0;background:#111">{svg}</body>', encoding="utf-8")
print("ok")