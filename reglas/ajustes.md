<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Ajustes de la corrida

## Segmentos: `herramientas/segmentos.json`

Cada segmento tiene:

| Campo | Para qué |
| --- | --- |
| `tipo` / `tipos` | Valor que se carga en la columna `tipo`, y otros valores que cuentan como de ese segmento |
| `terminos` | Búsquedas de Google Places, en orden; `prospectar.py` usa las que no se hicieron en los últimos 30 días |
| `senales` | Palabras de la web de la empresa y los puntos que suma cada una (máximo 30 en total) |
| `excluir_tipos`, `excluir_nombre` | Lo que se descarta solo (categoría de Maps y texto del nombre) |
| `roles` | Términos de `search_people` en LinkedIn, en orden |
| `gancho`, `secuencia`, `angulo` | Primera frase del email, carpeta de `campana/secuencia/` (vacío = la general) y el argumento de venta |

Para un segmento nuevo se copia un bloque y se cambia. Cuando un segmento se
queda sin términos frescos, se agregan rubros o productos puntuales a `terminos`
(rinden más que los genéricos).

## Variables de entorno

| Variable | Default | Qué controla |
| --- | --- | --- |
| `PROSPECCION_MAX_LEADS` | `20` | Empresas nuevas por corrida y por día |
| `PROSPECCION_MAX_MAPS_DIA` | `30` | Consultas a Google Places por día |
| `PROSPECCION_MAX_MAPS_MES` | `900` | Consultas por mes (para no salir de la franja gratuita) |
| `PROSPECCION_ROLES_LINKEDIN` | 40 cargos | Lista larga de cargos, separada por **coma** |
| `PROSPECCION_INDUSTRIAS` | 23 industrias | Verticales de LinkedIn, separadas por **punto y coma** |

- **Máximo 20 leads nuevos por día.** Los BDR no llegan a llamar más: lo que
  sobra queda sin trabajar.
- `uv run python herramientas/prospectar.py --estado` muestra las consultas
  usadas y cuántas candidatas rinde cada segmento por consulta.
- Si el BDR no dice qué segmento quiere, preguntale: sabe a quién va a llamar.
