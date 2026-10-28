<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Actividad y conversiones (campana/actividad.csv)

Es el historial de la secuencia: una fila por cada contacto con una empresa y por
cada resultado. `leads.csv` muestra solo el estado actual; la historia está acá.

- **Emails:** los anota solo `enviar_campana.py` (enviado, rebote, respondió).
- **LinkedIn y llamadas:** anotalos vos cada vez que se mande un mensaje o el BDR
  cuente una llamada:
  `uv run python campana/actividad.py registrar --empresa "<nombre>" --canal linkedin|llamada --resultado <r> [--paso 1-3] [--persona "<nombre>"] [--detalle "<texto>"]`
  - LinkedIn: `solicitud_enviada`, `mensaje_enviado` (con `--paso`).
  - Llamadas: `atendio`, `no_atendio`, `gatekeeper`, `numero_equivocado`.
- **Conversiones:** cuando el BDR cuente una respuesta, interés, reunión o baja,
  anotala con el canal y paso del contacto que la produjo: `respondio`,
  `interesado`, `reunion`, `no_interesado`, `baja`. Si no está claro qué contacto
  la produjo, preguntale al BDR. Si es una baja, además `estado_envio = baja`.
- **Una vez por día**, antes de mandar la campaña, revisá la bandeja:
  `uv run --with keyring python campana/enviar_campana.py --revisar`. Detecta
  respuestas en toda la secuencia, también después del email 3.
- "¿Cómo viene la secuencia?" → `uv run python campana/actividad.py embudo`
  (contactadas, respuestas y reuniones por paso). "¿Qué pasó con X?" →
  `uv run python campana/actividad.py historial "<nombre>"`.
- Nunca edites `actividad.csv` a mano ni borres filas: si algo quedó mal, agregá
  una fila nueva con `--detalle` que lo explique.
