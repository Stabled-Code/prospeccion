<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Verificar credenciales

Si algo falla o el usuario pide revisar las credenciales: `uv run --with keyring
--with google-api-python-client --with google-auth-oauthlib python herramientas/verificar.py`.
Prueba cada una contra su servicio y nunca muestra los valores. Si alguna da ERROR,
la solución es volver a correr el instalador y reemplazarla.
