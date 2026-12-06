# Revisa que todo el sistema funcione. No modifica nada.
# Uso:  powershell -ExecutionPolicy Bypass -File .\verificar.ps1

Set-Location $PSScriptRoot
$script:fallos = 0

function Show-Estado($nombre, $correcto, $solucion) {
    if ($correcto) {
        Write-Host "  [OK]    $nombre" -ForegroundColor Green
    } else {
        Write-Host "  [FALTA] $nombre" -ForegroundColor Red
        Write-Host "          Solución: $solucion" -ForegroundColor Yellow
        $script:fallos++
    }
}

function Get-CodigoWeb($url, $cuerpo) {
    try {
        if ($cuerpo) {
            $r = Invoke-WebRequest $url -Method Post -Body $cuerpo -ContentType 'application/json' -UseBasicParsing -TimeoutSec 15
        } else {
            $r = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 15
        }
        return [int]$r.StatusCode
    } catch {
        if ($_.Exception.Response) { return [int]$_.Exception.Response.StatusCode }
        return 0
    }
}

function Invoke-Consulta($sql) {
    $r = cmd /c "docker compose exec -T db psql -U evaluador -d evaluador -Atc `"$sql`" 2>nul"
    if ($LASTEXITCODE -eq 0) { return $r }
}

Write-Host "`nRevisando el evaluador...`n"

cmd /c "docker version >nul 2>&1"
$docker = $LASTEXITCODE -eq 0
Show-Estado "Docker Desktop" $docker "abre Docker Desktop y espera 'Engine running'."

$base = $false
if ($docker) {
    $salud = cmd /c "docker compose ps db --format {{.Health}} 2>nul"
    $base = "$salud" -eq "healthy"
}
Show-Estado "Base de datos" $base "en la carpeta del proyecto: docker compose up -d --wait"

foreach ($imagen in "gcc:14", "evaluador-analisis:1") {
    $hay = $false
    if ($docker) {
        cmd /c "docker image inspect $imagen >nul 2>&1"
        $hay = $LASTEXITCODE -eq 0
    }
    $como = if ($imagen -eq "gcc:14") { "docker pull gcc:14" } else { "en backend: docker build -t evaluador-analisis:1 analisis" }
    Show-Estado "Imagen $imagen" $hay $como
}

# Un ingreso con datos falsos debe responder 401: prueba la API y su conexión con la base.
$codigo = Get-CodigoWeb "http://127.0.0.1:8000/acceso" '{"codigo":"verificacion","clave":"verificacion"}'
$solucionApi = "en backend: .\.venv\Scripts\python.exe -m uvicorn api.principal:app --reload"
if ($codigo -eq 500) { $solucionApi = "la API responde con error: revisa la base y reiníciala (Ctrl+C y vuelve a ejecutarla)." }
Show-Estado "API (puerto 8000)" ($codigo -eq 401) $solucionApi

$trabajador = @(Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" |
    Where-Object { $_.CommandLine -match 'api\.trabajador' }).Count -gt 0
Show-Estado "Trabajador" $trabajador "en backend, en otra terminal: .\.venv\Scripts\python.exe -m api.trabajador"

$web = (Get-CodigoWeb "http://localhost:5173/") -eq 200
Show-Estado "Frontend (puerto 5173)" $web "en frontend: npm run dev"

if ($base) {
    $cuentas = Invoke-Consulta "select string_agg(codigo, ', ' order by id) from usuarios"
    Show-Estado "Cuentas registradas: $cuentas" ([bool]"$cuentas") "en backend: .\.venv\Scripts\python.exe -m api.crear_docente docente"
    $cola = Invoke-Consulta "select count(*) from entregas where estado in ('pendiente','en_proceso')"
    Write-Host "`n  Entregas en espera de evaluación: $cola"
}

if ($script:fallos -eq 0) {
    Write-Host "`nTodo funciona. Abre http://localhost:5173`n" -ForegroundColor Green
} else {
    Write-Host "`nHay $($script:fallos) punto(s) por resolver, empezando por el de más arriba.`n" -ForegroundColor Yellow
}
exit $script:fallos
