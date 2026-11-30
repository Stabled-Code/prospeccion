<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Personalización (email y LinkedIn)

Antes de cualquier envío, armá la fila de la empresa en `campana/personalizacion.csv`
leyendo su web y su LinkedIn:

```
place_id,empresa,email,first_name,cargo,productos,pais_proveedor,senal_frase,monto_tipico_usd,fuente,notas
```

- `empresa`: nombre corto como lo usaría una persona ("Prosermaco", no "Metalúrgica
  Prosermaco S.R.L.").
- `email`, `first_name`, `cargo`: de una persona concreta (LinkedIn, web). Si solo
  hay email general de la empresa, dejá `email` y `first_name` vacíos.
- `productos`: lo que importa o usa como insumo importado, en minúscula y corto
  ("planchas de acero", "repuestos para maquinaria agrícola").
- `pais_proveedor`: solo si la web o una noticia lo dice.
- `senal_frase`: una frase con algo reciente y verificable ("Y que están ampliando
  la planta de El Alto."). Vacía si no hay nada.
- `monto_tipico_usd`: solo si el usuario lo da o hay una fuente. **Nunca lo estimes.**
- `fuente`: URLs de donde sacaste cada dato.
- Todo dato que no esté publicado queda vacío; las plantillas sacan la frase sola.
- Mostrale al usuario las filas nuevas antes de la primera corrida de envío.
- **El segmento cambia el mensaje.** Sale de la columna `tipo` del lead
  (`herramientas/segmentos.json`): los importadores reciben la secuencia general
  ("Vi que X importa…"); los facilitadores, la de `campana/secuencia/facilitadores/`
  ("Vi que X ofrece…"). En facilitadores, `productos` es el **servicio** que
  publican ("pagos internacionales y mesa OTC", "despacho aduanero") y
  `pais_proveedor` va vacío.
- Para llenar la fila usá lo que devuelve `herramientas/web_contacto.py <web>`
  (título, descripción, señales) antes de leer nada más.

# Campaña por email (SMTP)

- Secuencia de 3 emails en `campana/secuencia/` (email 1 → 3 días → email 2 →
  5 días → email 3). Es automática: no hace falta aprobar cada email.
- Corré siempre primero la prueba y revisá la salida:
  `uv run --with keyring python campana/enviar_campana.py --tasa-hoy <X> --tasa-banco <Y>`
  y después lo mismo con `--enviar`.
- Las tasas del día **siempre las da el usuario**. Nunca las inventes ni las
  busques por tu cuenta; sin tasas, los emails 2 y 3 se saltean.
- Solo escribe a empresas con fila en `personalizacion.csv`. Antes de los emails
  2 y 3 revisa por IMAP si la persona respondió y, si respondió, la deja en
  `respondio`. El límite diario está en `campana/config.json`.
- Si alguien pide la baja, marcá `estado_envio = baja` y no le escribas más.
- Las credenciales (Google Maps, OpenRouter, SMTP) van en el almacén seguro del
  sistema vía `herramientas/credenciales.py`, nunca en archivos ni en el chat.

# Mensajes de LinkedIn

Usá la secuencia de `campana/linkedin.md` con los mismos datos de
`personalizacion.csv`, siguiendo las reglas semiautomáticas de arriba.
