<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# LinkedIn

LinkedIn es lo más lento y lo que más tokens gasta: se usa **solo para empresas
que se van a contactar**, nunca para candidatas ni para toda la corrida.

- Si `linkedin_url` ya está (lo trae la web de la empresa), no busques la empresa:
  andá directo a `get_company_profile` con el slug.
- Si no está: `search_companies` por nombre exacto, sin "Bolivia" (ignora
  ubicación e industria) → `get_company_profile`. Solo si el nombre y la sede en
  Bolivia coinciden, cargá `linkedin_url`, `linkedin_tamano` y `linkedin_sector`.
  Si no coinciden, no cargues nada.
- Las empresas chicas (talleres, distribuidoras de barrio, oficinas de una
  persona) casi nunca están: no las busques.
- Personas: `search_people` con `current_company=<ID>` y **un término corto por
  consulta** (`keywords` es frase exacta: varias palabras juntas devuelven cero).
  Los términos son los `roles` del segmento en `herramientas/segmentos.json`, en
  ese orden, hasta 3 consultas por empresa.
- Máximo 10 empresas por corrida y unas 50 consultas por semana.
- Mensajes y solicitudes: **semiautomático**. Redactá el mensaje (empresa, cargo,
  rubro, ángulo del segmento) y mostráselo al usuario. Recién con su aprobación
  explícita de ese mensaje puntual usá `connect_with_person` o `send_message`. La
  aprobación vale solo para ese mensaje.
- Nunca el mismo día que un email a esa empresa (mirá `fecha_envio`): va al día
  siguiente. Máximo 15 solicitudes o mensajes por día. Si la persona no es
  contacto, solicitud de conexión con nota corta.
- Registrá cada envío en `estado_linkedin` (`solicitud_enviada`, `conectado`,
  `mensaje_enviado`, `respondió`), `fecha_contacto_linkedin` y en
  `campana/actividad.csv` (`reglas/actividad.md`). No contactes dos veces a la
  misma persona.
- Ante un captcha, un pedido de login o un error de rate limit: cortá LinkedIn,
  guardá lo que tengas y avisá. No reintentes.
