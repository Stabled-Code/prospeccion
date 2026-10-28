# Instalador del sistema de prospección para Windows.
# Se corre desde la carpeta del paquete:  powershell -ExecutionPolicy Bypass -File instalador\instalar.ps1
# Pasos: 1) Git, Claude Code, uv y Python  2) copia del proyecto  3) Google Maps  4) OpenRouter y Enrich.so
#        5) SMTP  6) login de LinkedIn  7) Google Calendar  8) acceso directo que abre Claude con OpenRouter
param([switch]$SoloActualizar)  # Actualizar.bat: solo pasos 1 y 2 + verificación
$ErrorActionPreference = 'Stop'
# Python fijo en 3.12: en 3.15 algunas librerías (pyyaml) piden compilar con Visual C++.
$env:UV_PYTHON = '3.12'
[Environment]::SetEnvironmentVariable('UV_PYTHON', '3.12', 'User')
$OutputEncoding = [Text.UTF8Encoding]::new($false)
$Origen = Split-Path $PSScriptRoot -Parent
$Destino = Join-Path $env:USERPROFILE 'prospeccion'
$SinBom = [Text.UTF8Encoding]::new($false)

function Paso($texto) { Write-Host "`n== $texto ==" -ForegroundColor Cyan }
function Tiene($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refrescar-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'User') + ";$env:USERPROFILE\.local\bin"
}
function Credencial {
    Push-Location $Destino
    try { $input | uv run --quiet --with keyring python herramientas\credenciales.py @args }
    finally { Pop-Location }
}
function Tiene-Credencial($nombre) { Credencial tiene $nombre; $LASTEXITCODE -eq 0 }
function Pedir-Secreto($nombre, $texto) {
    if (Tiene-Credencial $nombre) {
        $r = Read-Host "$texto ya está guardada. ¿Reemplazarla? (s/N)"
        if ($r -notmatch '^[sS]') { return }
    }
    do {
        $seguro = Read-Host "$texto (pegá con clic derecho y Enter; no se ve)" -AsSecureString
        if ($seguro.Length -eq 0) { Write-Host 'Es obligatoria: sin ella la herramienta no funciona.' -ForegroundColor Yellow }
    } while ($seguro.Length -eq 0)
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($seguro)
    try { $plano = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    try { $plano | Credencial guardar $nombre --stdin }
    finally { $plano = $null }
}
function Abrir($texto, $url) {
    $r = Read-Host "$texto ¿Abrir $url ahora? (S/n)"
    if ($r -notmatch '^[nN]') { Start-Process $url }
}
function Guia-Google {
    Write-Host @'

Para Gmail o Google Workspace hace falta una "contraseña de aplicación"
(16 letras), no tu contraseña normal. Se crea una sola vez:

  1. Activá la verificación en dos pasos en tu cuenta de Google.
  2. Creá la contraseña de aplicación (nombre: "Prospección") y copiala.
  3. Si Google dice "The setting you are looking for is not available for your
     account", el admin de Workspace tiene que habilitarla en admin.google.com ->
     Seguridad -> Autenticación -> Verificación en 2 pasos -> tildar "Permitir que
     los usuarios activen la verificación en 2 pasos". Tarda unos minutos.

'@
    Abrir 'Paso 1:' 'https://myaccount.google.com/signinoptions/twosv'
    Abrir 'Paso 2:' 'https://myaccount.google.com/apppasswords'
    Write-Host 'Si todavía no la podés crear, cerrá esta ventana y volvé a correr el instalador'
    Write-Host 'cuando esté habilitada (lo ya cargado se conserva).'
    Write-Host 'Pegala abajo con clic derecho (o Ctrl+V / Ctrl+Shift+V). No se ve al pegar: después apretá Enter.'
}
function Preguntar($texto, $porDefecto) {
    $r = Read-Host "$texto [$porDefecto]"
    if ([string]::IsNullOrWhiteSpace($r)) { $porDefecto } else { $r.Trim() }
}
function Obligatorio($texto, $porDefecto) {
    do { $r = Preguntar $texto $porDefecto } while ([string]::IsNullOrWhiteSpace($r))
    $r
}
function Leer-Json($ruta) { [IO.File]::ReadAllText($ruta) | ConvertFrom-Json }
function Guardar-Json($ruta, $objeto) {
    [IO.File]::WriteAllText($ruta, ($objeto | ConvertTo-Json -Depth 5), $SinBom)
}

Paso '1/8 Programas necesarios (Git, Claude Code, uv, Python)'
if (-not (Tiene git)) {
    Write-Host 'Instalando Git (Claude Code lo necesita en Windows)...'
    if (-not (Tiene winget)) {
        Write-Host 'Falta Git y esta PC no tiene winget para instalarlo.' -ForegroundColor Yellow
        Write-Host 'Instalá Git desde https://git-scm.com/download/win (opciones por defecto)'
        Write-Host 'o "Instalador de aplicación" desde la Microsoft Store, y volvé a correr este instalador.'
        Read-Host 'Enter para cerrar'
        exit 1
    }
    winget install --id Git.Git -e --source winget --accept-package-agreements --accept-source-agreements
    Refrescar-Path
}
if (-not (Tiene claude)) {
    Write-Host 'Instalando Claude Code...'
    Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
    Refrescar-Path
}
if (-not (Tiene uv)) {
    Write-Host 'Instalando uv (Python y el servidor de LinkedIn)...'
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    Refrescar-Path
}
foreach ($c in 'git', 'claude', 'uv') {
    if (-not (Tiene $c)) { throw "No se pudo instalar $c. Instalalo a mano y volvé a correr el instalador." }
}
uv python find 3.12 *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Instalando Python 3.12...'
    uv python install 3.12
    uv python find 3.12 *> $null
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar Python. Instalalo desde python.org y volvé a correr el instalador.' }
}
$version = uv run --quiet python --version 2>&1
Write-Host "Git, Claude Code, uv y Python ($version): ok" -ForegroundColor Green

Paso "2/7 Copiando el proyecto a $Destino"
New-Item -ItemType Directory -Force $Destino | Out-Null
# Al reinstalar se conservan los datos ya cargados en los config.json.
$respaldo = Join-Path $env:TEMP 'prospeccion-config'
Remove-Item $respaldo -Recurse -Force -ErrorAction SilentlyContinue
$configs = 'config.json', 'campana\config.json'
foreach ($f in $configs) {
    $ruta = Join-Path $Destino $f
    if (Test-Path $ruta) {
        New-Item -ItemType Directory -Force (Split-Path (Join-Path $respaldo $f)) | Out-Null
        Copy-Item $ruta (Join-Path $respaldo $f)
    }
}
# Los datos de leads y de llamadas son de cada persona: no se copian ni se pisan.
robocopy $Origen $Destino /E /XD instalador __pycache__ /NFL /NDL /NJH /NJS /NP `
    /XF leads.csv personalizacion.csv actividad.csv llamadas_codificadas.csv leads_resumen.csv enrich_telefonos.csv .DS_Store | Out-Null
if ($LASTEXITCODE -ge 8) { throw "No se pudo copiar el proyecto (robocopy $LASTEXITCODE)." }
foreach ($f in 'leads.csv', 'campana\personalizacion.csv') {
    $ruta = Join-Path $Destino $f
    if (-not (Test-Path $ruta)) {
        # Cada persona arranca con el archivo vacío (solo encabezado).
        $encabezado = Get-Content (Join-Path $Origen $f) -TotalCount 1 -Encoding UTF8
        [IO.File]::WriteAllText($ruta, "$encabezado`n", $SinBom)
    }
}

foreach ($f in $configs) {
    $anterior = Join-Path $respaldo $f
    if (Test-Path $anterior) {
        Push-Location $Destino
        try { uv run --quiet python herramientas\fusionar_config.py $anterior $f }
        finally { Pop-Location }
    }
}
Remove-Item $respaldo -Recurse -Force -ErrorAction SilentlyContinue

if ($SoloActualizar) {
    Paso 'Actualización: limpiando la caché del servidor de LinkedIn'
    uv cache clean mcp-server-linkedin *> $null
    Write-Host 'Verificando cada credencial contra su servicio...'
    Push-Location $Destino
    try { uv run --quiet --with keyring --with google-api-python-client --with google-auth-oauthlib python herramientas\verificar.py } finally { Pop-Location }
    Write-Host "`nActualizado. Cerrá las ventanas de Claude y abrí 'Prospección Stabled' de nuevo." -ForegroundColor Green
    Read-Host 'Enter para cerrar'
    exit 0
}

Paso '3/8 Google Maps'
Write-Host 'API key de Google Cloud con acceso al MCP de Google Maps (mapstools.googleapis.com).'
Pedir-Secreto 'google_maps' 'API key de Google Maps'

Paso '4/8 OpenRouter'
Pedir-Secreto 'openrouter' 'API key de OpenRouter (sk-or-v1-...)'
$cfgRuta = Join-Path $Destino 'config.json'
$cfg = Leer-Json $cfgRuta
Write-Host "Modelo: $($cfg.openrouter.modelo) (se cambia en config.json)"
Write-Host 'Enrich.so valida los emails antes de cargarlos.'
Pedir-Secreto 'enrich_so' 'API key de Enrich.so'

Paso '5/8 Email (SMTP)'
$smtpRuta = Join-Path $Destino 'campana\config.json'
$smtp = Leer-Json $smtpRuta
$limpio = { param($v, $d) if ("$v" -match 'COMPLETAR') { $d } else { $v } }
$smtp.nombre = Obligatorio 'Nombre y apellido' (& $limpio $smtp.nombre '')
$smtp.rol = Preguntar 'Rol' (& $limpio $smtp.rol 'Business Development Representative')
$smtp.usuario = Obligatorio 'Tu email' (& $limpio $smtp.usuario '')
$smtp.host = Preguntar 'Servidor SMTP' (& $limpio $smtp.host 'smtp.gmail.com')
$smtp.imap_host = $smtp.host -replace '^smtp\.', 'imap.'
Guardar-Json $smtpRuta $smtp
if ($smtp.host -match 'gmail|google' -and -not (Tiene-Credencial 'smtp')) { Guia-Google }
Pedir-Secreto 'smtp' 'Contraseña de aplicación'

Paso '6/8 LinkedIn'
function LinkedIn-Ok { (uvx mcp-server-linkedin@latest --status 2>&1 | Out-String) -match 'Session is valid' }
if (LinkedIn-Ok) {
    Write-Host 'Sesión de LinkedIn: ok' -ForegroundColor Green
} else {
    Write-Host 'Hay que iniciar sesión en LinkedIn (obligatorio). Se abre un navegador.'
    do {
        Read-Host 'Enter para abrir el navegador de LinkedIn' | Out-Null
        uvx mcp-server-linkedin@latest --login
    } until (LinkedIn-Ok)
    Write-Host 'Sesión de LinkedIn: ok' -ForegroundColor Green
}

Paso '7/8 Google Calendar (para agendar reuniones)'
function Agenda { Push-Location $Destino; try { uv run --quiet --with keyring --with google-api-python-client --with google-auth-oauthlib python campana\agenda.py @args } finally { Pop-Location } }
function Agenda-Ok { (Agenda estado | Out-String) -match 'autorizado\s*$' }
if (Agenda-Ok) {
    Write-Host 'Google Calendar: ok' -ForegroundColor Green
} else {
    Write-Host 'Se abre el navegador: elegí tu cuenta de Stabled y aceptá los permisos (obligatorio).'
    do {
        Read-Host 'Enter para abrir el navegador' | Out-Null
        Agenda autorizar
    } until (Agenda-Ok)
    Write-Host 'Google Calendar: ok' -ForegroundColor Green
}

Paso '8/8 Acceso directo'
$atajo = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Prospección Stabled.lnk'))
$atajo.TargetPath = 'powershell.exe'
$atajo.Arguments = "-NoExit -ExecutionPolicy Bypass -File `"$Destino\iniciar.ps1`""
$atajo.WorkingDirectory = $Destino
$atajo.Save()

Write-Host "`nListo. Abrí 'Prospección Stabled' en el escritorio (o doble clic en $Destino\Iniciar.bat)." -ForegroundColor Green
Write-Host 'Verificando cada credencial contra su servicio...'
Push-Location $Destino
try { uv run --quiet --with keyring --with google-api-python-client --with google-auth-oauthlib python herramientas\verificar.py } finally { Pop-Location }
Read-Host 'Enter para cerrar'
