<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Plan B: buscar con el MCP de Google Maps

Solo si `prospectar.py` avisa que no puede usar Places API (falta habilitarla en
Google Cloud; lo resuelve el administrador). Avisale al usuario una vez.

- Usá solo `search_places`, con `languageCode: "es"`, `regionCode: "BO"`,
  `textQuery` = "<término> en <ciudad>, Bolivia" y `locationBias` circular:

  | Ciudad | Latitud | Longitud | Radio |
  | --- | --- | --- | --- |
  | Santa Cruz de la Sierra | -17.7833 | -63.1821 | 30000 m |
  | Cochabamba | -17.3895 | -66.1568 | 25000 m |
  | La Paz | -16.4897 | -68.1193 | 15000 m |
  | El Alto | -16.5045 | -68.1633 | 15000 m |

  `{"circle": {"center": {"latitude": -17.7833, "longitude": -63.1821}, "radius": 30000}}`
- Los términos son los del segmento (`herramientas/segmentos.json`). El sesgo no
  restringe: descartá lo que caiga fuera de la ciudad, y también ferreterías,
  minoristas, talleres y cerrajerías salvo que el nombre muestre que fabrican.
- No pagina: cubrí más variando términos. Hacé las búsquedas de a una y cortá al
  llegar a la cantidad pedida (máximo 20 empresas y 30 búsquedas).
- La búsqueda por rubro no trae teléfono: una consulta por empresa elegida,
  `textQuery` = "<nombre exacto> <ciudad> número de teléfono", `pageSize: 1`,
  verificando que el `place.id` sea el mismo. Si no viene, no hay.
- Escribí las elegidas en `analisis/candidatas.json` (lista de objetos con
  `empresa`, `ciudad`, `place_id`, `link_maps`, `telefonos` como `<número> (maps)`
  y `web` si la hay) y completalas sin leer las webs vos:
  `uv run --with phonenumbers python herramientas/prospectar.py --web analisis/candidatas.json --segmento <segmento>`
- Después seguí desde el paso 2 de la corrida normal.
