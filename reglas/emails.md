<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Emails

No se usa ningún validador de pago. La regla es simple: **solo se cargan emails
publicados** por la empresa.

- La fuente es su web: `uv run --with phonenumbers python herramientas/web_contacto.py <web>`
  (la corrida ya lo hace sola). El script descarta los emails de plantilla y los
  de dominios que no reciben correo (consulta MX gratuita).
- Un email que pasa el usuario, o que figura en LinkedIn o en Maps, también vale:
  antes de cargarlo, `... web_contacto.py --mx <email>`. Si dice que el dominio no
  recibe correo, no se carga.
- **Nunca se adivinan emails por patrón** (`nombre@dominio`, `jperez@…`): sin un
  validador no hay forma de distinguirlos de una dirección inventada, y los
  rebotes dañan la reputación de la casilla de envío.
- Si hay email de una persona concreta publicado, va a `personalizacion.csv` con
  su nombre y cargo; el general de la empresa (`info@`, `ventas@`) va en la
  columna `email` de `leads.csv`.
- Los rebotes los marca `enviar_campana.py` (`estado_envio = rebote`): a esa
  dirección no se le vuelve a escribir.
