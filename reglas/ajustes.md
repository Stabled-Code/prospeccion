<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Ajustes de la corrida (variables de entorno)

`herramientas/ajustes.py` los lee. Los valores por defecto ya sirven; se pisan
por entorno sin tocar el código:

| Variable | Default | Qué controla |
| --- | --- | --- |
| `PROSPECCION_MAX_LEADS` | `20` | Leads **nuevos** por corrida |
| `PROSPECCION_ROLES_LINKEDIN` | 40 cargos | Cargos de `search_people`, separados por **coma** |
| `PROSPECCION_INDUSTRIAS` | 23 industrias | Verticales objetivo, separadas por **punto y coma** |
| `PROSPECCION_TERMINOS_EMPRESA` | 15 términos | Palabras de nombre de empresa, separadas por **coma** |

`PROSPECCION_INDUSTRIAS` usa punto y coma porque los nombres de industria de
LinkedIn tienen comas adentro ("Agricultura, ganadería, ingeniería forestal").

- **Máximo 20 leads nuevos por corrida.** Los BDR no atienden más de un puñado
  de llamadas: si la corrida levanta 55 empresas quedan sin trabajar y el
  esfuerzo se pierde. Si hay más candidatas que el tope, quedate con las más
  prometedoras y dejá el resto anotado en el reporte para la próxima.
- **Antes de cada corrida, preguntá qué industria quiere buscar el BDR.** No
  elijas vos el vertical: el BDR sabe a quién va a llamar y a quién no. Con la
  respuesta, esa corrida va sólo sobre ese vertical (se puede fijar con
  `PROSPECCION_INDUSTRIAS=<la elegida>`) y el tope de `PROSPECCION_MAX_LEADS` se
  gasta entero ahí, en vez de repartirse entre 23 verticales y quedar en migajas.
- Los roles por defecto cubren los dos perfiles que importan para vender
  insumos importados: quien **firma el gasto** (Gerente General, Dueño,
  Propietario, Socio, CEO, CFO, Gerente de Finanzas, Tesorero…) y quien
  **importa** (Comercio Exterior, Importaciones, Jefe de Importaciones, Compras
  Internacionales, Procurement, Jefe de Compras…). Buscá en ese orden.
