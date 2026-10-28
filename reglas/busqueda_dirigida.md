<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Búsqueda dirigida: los mejores prospectos de una empresa

Cuando el usuario pide los mejores contactos de una empresa puntual (por nombre o
con su URL de LinkedIn, ej. `linkedin.com/company/madisabolivia/people/`):

1. `get_company_profile` con el slug de la URL para obtener el ID de la empresa.
2. `search_people` con `current_company=<ID>` y **un término corto por consulta**,
   en este orden y hasta 5 consultas: `Gerente General`, `Finanzas`,
   `Importaciones`, `Comercio Exterior`, `Compras`.
3. Quedate solo con quienes trabajan hoy en esa empresa y ordenalos por quién
   decide o ejecuta los pagos al exterior: finanzas o tesorería e importaciones o
   comercio exterior primero, después gerencia general o dueños, después compras.
4. Para los 5 mejores, buscá el teléfono en Enrich.so con su URL de LinkedIn:
   `uv run --with keyring python herramientas/enrich.py --telefono <url>`.
   Cuesta 500 créditos solo si encuentra y nunca repite a una persona. Para más
   de 5 personas, pedí confirmación antes.
   Y sus emails: `uv run --with keyring python herramientas/enrich.py --email <url>
   --nombre "<Nombre Apellido>" --dominio <dominio de la web de la empresa>`.
   Da el **profesional** (solo si valida; es el que va a la campaña: cargalo en
   `campana/personalizacion.csv` con nombre y cargo) y el **personal** (de la base
   de Enrich.so, sin verificar: no se carga ni va a la campaña; mencionalo en el reporte). Si dice
   "no se pudo comprobar el dominio", el servidor de esa empresa está frenando
   consultas: reintentá otro día, no cargues nada adivinado.
5. Cargá cada número en `telefonos` de la empresa con fuente `enrich` y el nombre
   y cargo: `+591 7xxxxxxx (enrich, <nombre> - <cargo>)`, y normalizá. Si el número
   es de otro país, descartalo.
6. Mostrá una tabla: persona, cargo, perfil, teléfono, emails y créditos usados.
   Enrich.so tiene poca cobertura en Bolivia (en la prueba del 26/10 encontró 1 de
   10): avisale al usuario si no aparece nada, es lo esperable.
