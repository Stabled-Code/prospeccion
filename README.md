# Prospección Stabled

Herramienta de prospección B2B para Bolivia. Un BDR abre Claude Code en esta
carpeta, pide en lenguaje natural ("buscame 15 facilitadoras de pagos en Santa
Cruz", "lista de llamadas de hoy", "mandá la campaña") y el modelo ejecuta los
scripts de este repo siguiendo las reglas de `CLAUDE.md`.

No usa ninguna API de leads de pago. Las únicas fuentes son **Google Places**,
**la web de cada empresa** y, solo al momento de contactar, **LinkedIn**. El
modelo se usa para decidir y redactar, no para leer HTML ni recorrer resultados.

## Cómo funciona

```
pedido del BDR
   │
   ▼
prospectar.py ── Google Places (Text Search) ── teléfono + web en la misma consulta
   │              descarta lo que ya está en leads.csv, minoristas y cierres
   ▼
web_contacto.py ─ lee la web de cada candidata: emails, teléfonos, WhatsApp, LinkedIn, señales
   │
   ▼
analisis/candidatas.json (con puntaje) ── el modelo descarta las que no son del segmento
   │
   ▼
agregar_leads.py ── leads.csv  ──►  lista_llamadas.py · enviar_campana.py · LinkedIn · agenda.py
                                         └────────── campana/actividad.csv (historial y embudo)
```

Una corrida de 20 empresas son un comando de búsqueda, una mirada del modelo a
una tabla de 20 líneas y un comando de carga.

## Segmentos

A quién se le busca está en [`herramientas/segmentos.json`](herramientas/segmentos.json):

| Segmento | Quiénes son | Ángulo |
| --- | --- | --- |
| `importadores` | importadoras, distribuidoras, representantes de marcas | pagan a proveedores del exterior desde bolivianos |
| `exportadores` | exportadoras y agroexportadoras | pagan insumos y servicios del exterior |
| `metalurgicas` | metalúrgicas y metalmecánicas | pagan acero e insumos importados |
| `facilitadores` | facilitadoras de pagos internacionales (tipo Lizzanel Trade o JH Safe), mesas OTC y casas de cambio, trading y sourcing, despachantes de aduana, agentes de carga | cada una concentra los pagos de muchos importadores |

Cada segmento define sus términos de búsqueda, las palabras de la web que suman
puntaje, qué se descarta solo, los cargos a buscar en LinkedIn, la primera frase
del email y su secuencia. Para sumar un segmento se copia un bloque y se edita;
no hay que tocar código. Detalle en [`reglas/ajustes.md`](reglas/ajustes.md).

**Puntaje (0–100):** teléfono 25 (+5 si hay más de uno), web que responde 15,
email publicado 15, señales del segmento hasta 30, LinkedIn 5, 15 o más reseñas
en Maps 5. Ordena las candidatas; no se guarda en `leads.csv`.

## Requisitos

- macOS o Windows.
- [Claude Code](https://claude.com/claude-code), [uv](https://docs.astral.sh/uv/) y
  Python 3.12 (los instala el instalador).
- Una API key de Google Cloud (ver abajo).
- Una API key de OpenRouter: el modelo sale de `config.json`.
- Una casilla de email con SMTP e IMAP (en Gmail, contraseña de aplicación).
- Una cuenta de LinkedIn y, para agendar, Google Calendar.

## Configuración

### 1. Google Cloud (administrador, una sola vez)

En el proyecto de Google Cloud de la clave:

1. Habilitar **Places API (New)** — la usa `prospectar.py`.
2. Habilitar el MCP de Google Maps (`mapstools.googleapis.com`) — es el plan B
   (`reglas/maps_mcp.md`) si Places no está disponible.
3. Si la clave tiene **restricción de APIs**, agregar las dos a la lista.
4. Para agendar reuniones: habilitar Google Calendar y crear el cliente OAuth
   como se explica en [`instalador/README.md`](instalador/README.md).

> Hoy la clave cargada en esta máquina responde 403 a Places API (New): hasta
> hacer los pasos 1 y 3, `prospectar.py` no puede buscar y se usa el plan B.

### 2. Instalar en la máquina de cada BDR

- **macOS:** clic derecho en `instalador/Instalar.command` → Abrir.
- **Windows:** doble clic en `instalador\Instalar.bat`.

Copia el proyecto a `~/prospeccion`, pide las claves (Google, OpenRouter, SMTP),
abre el login de LinkedIn, autoriza Google Calendar y deja el acceso directo
**Prospección Stabled**. Las claves van al Llavero de macOS o al Administrador de
credenciales de Windows (servicio `prospeccion-stabled`), nunca a archivos.

Para llevar una versión nueva a una instalación existente:
`instalador/Actualizar.command` o `instalador\Actualizar.bat`. No toca leads,
historial ni claves.

### 3. Verificar

```bash
uv run --with keyring --with google-api-python-client --with google-auth-oauthlib python herramientas/verificar.py
```

Prueba cada credencial contra su servicio (incluida Places API) sin mostrar
ninguna clave.

### 4. Datos del remitente y del modelo

- `campana/config.json`: nombre, rol, casilla, servidores SMTP/IMAP, límite
  diario de emails y días entre emails.
- `config.json`: modelo de OpenRouter para la sesión (`modelo`) y para las tareas
  internas (`modelo_rapido`).

## Uso diario

Abrir **Prospección Stabled** (o `./iniciar.sh` en esta carpeta) y pedir:

| Pedido | Qué pasa |
| --- | --- |
| "Buscá 20 importadoras de repuestos en Cochabamba" | corrida de búsqueda y carga en `leads.csv` |
| "Buscá facilitadoras de pagos" | lo mismo con el segmento `facilitadores`, en las cuatro ciudades |
| "Lista de llamadas de hoy" | empresas a llamar, en orden, con sus teléfonos |
| "Llamé a X, atendió la secretaria" | marca el número y anota la llamada |
| "Armá la personalización de X" / "mandá la campaña" | secuencia de 3 emails según el segmento |
| "Mejores contactos de X" | personas por cargo en LinkedIn y cómo llegar a ellas |
| "Agendá con X el jueves a las 10" | invitación de Calendar con Meet |
| "¿Cómo viene la secuencia?" | embudo por paso |

Los mismos pasos, a mano:

```bash
# Buscar (deja las candidatas en analisis/candidatas.json)
uv run --with keyring --with phonenumbers python herramientas/prospectar.py --segmento facilitadores --ciudad "Santa Cruz" --max 10
uv run --with keyring --with phonenumbers python herramientas/prospectar.py --segmento importadores --termino "importadora de llantas"

# Cargar las elegidas
uv run --with phonenumbers python herramientas/agregar_leads.py analisis/candidatas.json --solo 1,2,5-8

# Contactos de una web puntual / comprobar el dominio de un email
uv run --with phonenumbers python herramientas/web_contacto.py https://empresa.com.bo --segmento importadores
uv run --with phonenumbers python herramientas/web_contacto.py --mx contacto@empresa.com.bo

# Llamadas, campaña y embudo
uv run python herramientas/lista_llamadas.py --max 20
uv run --with keyring python campana/enviar_campana.py --tasa-hoy 6,90 --tasa-banco 7,10          # prueba
uv run --with keyring python campana/enviar_campana.py --tasa-hoy 6,90 --tasa-banco 7,10 --enviar
uv run python campana/actividad.py embudo

# Consultas a Google usadas hoy y en el mes
uv run python herramientas/prospectar.py --estado
```

## Costos

| Recurso | Cuánto se usa | Cómo se controla |
| --- | --- | --- |
| Google Places Text Search (nivel Enterprise, por traer teléfono y web) | 1 consulta = hasta 20 empresas. Una corrida de 20 suele llevar 3 a 8 | 1.000 consultas gratis por mes y después unos USD 35 cada 1.000, según la [lista de precios de Google](https://developers.google.com/maps/billing-and-pricing/pricing) (revisarla: cambia). Topes propios: 30 por día y 900 por mes |
| Webs de las empresas, comprobación MX | gratis | — |
| Modelo (OpenRouter) | una tabla corta por corrida, la redacción de mensajes | `CLAUDE.md` corto, reglas por tarea que se leen solo cuando hacen falta, `/clear` entre corridas |
| LinkedIn | gratis, pero lento y pesado en tokens | solo para empresas que se van a contactar; máximo 10 por corrida |

Lo que evita gasto, en orden de impacto:

1. **Teléfono y web vienen en la misma consulta** que la búsqueda: antes era una
   consulta extra por cada empresa.
2. **El modelo no lee HTML ni resultados crudos**: los scripts filtran, extraen y
   resumen; el modelo ve una línea por empresa.
3. **No se repite una búsqueda** (término + ciudad) en 30 días, y la corrida
   corta sola al juntar la cantidad o tras cuatro consultas sin nada nuevo
   (`analisis/consultas_maps.csv`).
4. **Sin validador de emails**: solo se cargan emails publicados cuyo dominio
   recibe correo. No se adivinan direcciones.

## Estructura

```
CLAUDE.md                  reglas que el modelo lee en cada sesión (alcance, flujo, formato)
reglas/                    reglas por tarea, leídas solo al hacer esa tarea
herramientas/
  segmentos.json           segmentos: términos, señales, exclusiones, cargos, secuencia
  prospectar.py            búsqueda en Google Places + lectura de webs + puntaje
  web_contacto.py          emails, teléfonos, WhatsApp y redes publicados en una web; chequeo MX
  agregar_leads.py         única forma de escribir leads.csv (respaldo, sin duplicados, tope diario)
  lista_llamadas.py        lista de llamadas del día
  telefonos.py             normaliza la columna de teléfonos
  ajustes.py               topes y listas configurables por entorno
  credenciales.py          claves en el almacén seguro del sistema
  verificar.py             prueba cada credencial contra su servicio
campana/
  enviar_campana.py        secuencia de 3 emails por SMTP, con detección de respuestas por IMAP
  secuencia/               plantillas generales; secuencia/facilitadores/ para ese segmento
  linkedin.md              mensajes de LinkedIn (semiautomáticos)
  actividad.py             historial y embudo (actividad.csv)
  agenda.py                reuniones en Google Calendar
instalador/                instaladores y actualizadores para macOS y Windows
analisis/                  datos de trabajo: candidatas, respaldos, registro de consultas (no se versiona)
leads.csv                  la base de empresas (no se versiona)
```

`*.csv` y `analisis/` están en `.gitignore`: los datos de leads y las claves
nunca van al repositorio.

## Reglas que no se negocian

- Nunca se inventa un teléfono ni un email; solo se carga lo publicado.
- `leads.csv` se escribe únicamente con `agregar_leads.py`.
- Máximo 20 empresas nuevas por día: es lo que un BDR llega a trabajar.
- Los mensajes de LinkedIn y las invitaciones de Calendar salen solo con el OK
  del BDR a ese envío puntual.
- En la instalación de los BDR la herramienta es solo para prospección
  (sección «Alcance» de `CLAUDE.md`).

## Desarrollo

- Esta carpeta es el original; lo que usa cada BDR es la copia instalada en
  `~/prospeccion`. Los cambios se hacen acá y llegan con `Actualizar`.
- Los scripts no tienen dependencias fijas: se corren con `uv run --with <paquete>`.
- Si Google cambia el formato de Places o falta habilitarla, el camino de
  respaldo es `reglas/maps_mcp.md` más `prospectar.py --web`.
