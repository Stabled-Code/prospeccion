<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Agendar reuniones (Google Calendar)

`A="uv run --with keyring --with google-api-python-client --with google-auth-oauthlib python campana/agenda.py"`

- Cuando el BDR quiera agendar ("agendá con Rosalinda el jueves a las 10"):
  1. Conseguí el email de la persona (`personalizacion.csv`). Si no hay,
     pedíselo al BDR: sin email no se puede invitar.
  2. Si el BDR no dio hora, mostrale los libres: `$A libre --dia AAAA-MM-DD`.
  3. Corré `$A agendar --empresa "<empresa>" --email <email> --nombre "<nombre>"
     --inicio "AAAA-MM-DD HH:MM" --canal <llamada|email|linkedin> [--paso N]` **sin**
     `--confirmar` y mostrale el resumen.
  4. Recién con su OK, lo mismo con `--confirmar`. Google le manda la invitación al
     prospecto con link de Meet: es un envío externo, nunca sin el OK del BDR.
- `--canal` y `--paso` son el contacto que consiguió la reunión. El script ya la
  anota en `campana/actividad.csv` como `reunion`: no la registres dos veces.
- La hora es la de Bolivia (`zona_horaria` en `campana/config.json`). Si el
  prospecto está en otro país, aclaráselo al BDR antes de confirmar.
- Si dice "Falta autorizar Google Calendar", corré `$A autorizar` (abre el navegador).
- Reuniones con alguien del equipo de Stabled (no prospectos): agregá `--interna`,
  así no se anotan en el historial ni cuentan en el embudo.
