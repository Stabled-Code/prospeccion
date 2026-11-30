<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Búsqueda dirigida: los mejores contactos de una empresa

Cuando el usuario pide los mejores contactos de una empresa puntual (por nombre o
con su URL de LinkedIn):

1. Si la empresa tiene web: `uv run --with phonenumbers python
   herramientas/web_contacto.py <web>` y cargá con `agregar_leads.py` los
   teléfonos y emails que no estuvieran.
2. Leé `reglas/linkedin.md`. `get_company_profile` con el slug para obtener el ID.
3. `search_people` con `current_company=<ID>`, un término corto por consulta, con
   los `roles` del segmento de la empresa (`herramientas/segmentos.json`), hasta
   5 consultas.
4. Quedate solo con quienes trabajan hoy ahí y ordenalos por quién decide o
   ejecuta los pagos al exterior: finanzas o tesorería e importaciones o comercio
   exterior primero, después gerencia general o dueños, después compras. En
   facilitadores: dueño o gerente general, después tesorería u operaciones.
5. Mostrá una tabla: persona, cargo, perfil de LinkedIn y por qué va en ese
   orden, más los teléfonos de la empresa para pedir por esa persona.

No hay búsqueda de teléfonos ni emails personales: no se usan APIs de datos de
personas. A la persona se llega llamando a la empresa y pidiendo por ella, o por
LinkedIn. Solo se carga un email personal si está publicado (ver `reglas/emails.md`).
