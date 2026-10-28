# Instaladores

## macOS

1. Copiá la carpeta `prospeccion` a la Mac.
2. En Finder, clic derecho en `instalador/Instalar.command` → **Abrir** (la primera
   vez macOS pide confirmar porque el archivo viene de otra máquina).
3. Al terminar queda **Prospección Stabled** en el escritorio: abre Claude Code en
   `~/prospeccion` apuntando a OpenRouter solo para esa sesión.

Las claves van al Llavero de macOS (servicio `prospeccion-stabled`).

# Actualizar una instalación existente

Doble clic en `instalador/Actualizar.bat` (Windows) o `instalador/Actualizar.command` (Mac).
Solo hace los pasos 1 y 2 (programas con Python 3.12 y copia de las herramientas), limpia la
caché del servidor de LinkedIn y verifica las credenciales. No toca datos ni claves.

# Windows

## Uso hoy (sin .exe)

1. Copiá la carpeta `prospeccion` entera a la PC con Windows (zip, Drive, USB).
2. Doble clic en `instalador\Instalar.bat`.
3. Al terminar queda un acceso directo **Prospección Stabled** en el escritorio.
   Abre Claude Code en `%USERPROFILE%\prospeccion`, apuntando a OpenRouter solo
   para esa sesión.

## Qué hace `instalar.ps1`

1. Instala Git, Claude Code, uv y Python si faltan (Python lo instala uv, sin pedir administrador).
2. Copia el proyecto a `%USERPROFILE%\prospeccion`. `leads.csv`, la personalización y la
   tabla de actividad arrancan vacíos y nunca se pisan al reinstalar.
3. Pide la API key de Google Maps.
4. Pide la API key de OpenRouter (el modelo sale de `config.json`: DeepSeek V4.1 Flash) y la de
   Enrich.so para validar emails (obligatoria).
5. Pide los datos SMTP y la contraseña.
6. Verifica la sesión de LinkedIn y, si no hay, abre el login (`uvx mcp-server-linkedin@latest --login`).
7. Autoriza Google Calendar (abre el navegador: cuenta de Stabled y aceptar permisos), para agendar reuniones.
8. Crea el acceso directo.

Todas las claves y el login de LinkedIn son obligatorios: el instalador no avanza sin ellos.
Las claves van al Administrador de credenciales de Windows (servicio
`prospeccion-stabled`), nunca a archivos. Se puede correr de nuevo para cambiar
cualquier dato.

## Pendiente: convertirlo en .exe

Hay que hacerlo en una PC con Windows. Lo más simple es **Inno Setup**: empaqueta
la carpeta en un único `setup.exe` que la descomprime y al final corre
`instalar.ps1`. Antes, probar `Instalar.bat` a mano en una Windows limpia.

# Antes de repartir: Google Calendar (una sola vez, administrador)

1. Habilitar la API en `console.cloud.google.com/apis/library/calendar-json.googleapis.com`.
2. Google Auth Platform → Marca: nombre `Prospección Stabled`. Público: tipo **Interno**
   (si queda Externo, los BDRs ven "app no verificada" y la autorización vence a los 7 días).
3. Google Auth Platform → Clientes → Crear cliente: **App de escritorio** → Descargar JSON.
4. Guardarlo como `herramientas/google_calendar_cliente.json` antes de armar el zip.

Permisos que pide: ver horarios libres/ocupados y crear eventos. Cada BDR autoriza su cuenta
en el paso 7/8 del instalador.
