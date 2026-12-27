# Controla Ollama en Windows: .\modelo subir | bajar | estado | quitar-inicio
param(
    [ValidateSet('subir', 'bajar', 'estado', 'quitar-inicio')]
    [string]$Accion = 'estado'
)

$carpeta = Join-Path $env:LOCALAPPDATA 'Programs\Ollama'
$programa = Join-Path $carpeta 'ollama.exe'
$inicio = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup\Ollama.lnk'
$url = 'http://127.0.0.1:11434'
$esperaMaxima = 120

function Get-OllamaProcess {
    Get-CimInstance Win32_Process | Where-Object {
        $_.ExecutablePath -and $_.ExecutablePath.StartsWith("$carpeta\", [StringComparison]::OrdinalIgnoreCase)
    }
}

function Test-OllamaReady {
    try { $null = Invoke-RestMethod "$url/api/version" -TimeoutSec 3; return $true } catch { return $false }
}

function Show-Estado {
    $procesos = @(Get-OllamaProcess)
    if (-not $procesos) {
        Write-Host 'Ollama está DETENIDO.'
    } elseif (-not (Test-OllamaReady)) {
        Write-Host 'Ollama está abierto, pero todavía no responde.'
    } else {
        $mb = [int](($procesos | Measure-Object WorkingSetSize -Sum).Sum / 1MB)
        Write-Host "Ollama está ACTIVO y usa $mb MB de memoria."
        $cargados = @((Invoke-RestMethod "$url/api/ps" -TimeoutSec 5).models)
        if ($cargados) { Write-Host "Modelos cargados: $($cargados.name -join ', ')" }
        else { Write-Host 'No hay modelos cargados.' }
    }
    if (Test-Path $inicio) {
        Write-Host 'Aviso: Ollama se abre solo al iniciar Windows. Para evitarlo: .\modelo quitar-inicio'
    }
}

function Start-Ollama {
    if (-not (Test-Path $programa)) {
        Write-Host "No encuentro Ollama en $carpeta. Instálalo desde https://ollama.com/download"
        exit 1
    }
    if (Test-OllamaReady) { Write-Host 'Ollama ya estaba activo.'; return }
    if (-not (Get-OllamaProcess)) {
        Start-Process $programa -ArgumentList 'serve' -WindowStyle Hidden
    }
    Write-Host 'Iniciando Ollama (la primera vez puede tardar un minuto)...'
    $limite = (Get-Date).AddSeconds($esperaMaxima)
    while ((Get-Date) -lt $limite) {
        if (Test-OllamaReady) { Write-Host 'Listo: Ollama está ACTIVO.'; return }
        Start-Sleep -Milliseconds 500
    }
    Write-Host "Ollama no respondió en $esperaMaxima segundos. Prueba: .\modelo bajar, y luego: .\modelo subir"
    exit 1
}

function Stop-Ollama {
    $procesos = @(Get-OllamaProcess)
    if (-not $procesos) { Write-Host 'Ollama ya estaba detenido.'; return }
    # Primero la aplicación de la bandeja, porque puede volver a abrir el servidor.
    $procesos | Sort-Object { $_.Name -ne 'ollama app.exe' } | ForEach-Object {
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
    for ($i = 0; $i -lt 20 -and (Get-OllamaProcess); $i++) { Start-Sleep -Milliseconds 250 }
    if (Get-OllamaProcess) { Write-Host 'Algún proceso de Ollama sigue abierto. Repite: .\modelo bajar'; exit 1 }
    Write-Host 'Listo: Ollama está DETENIDO y su memoria quedó libre.'
}

function Remove-Inicio {
    if (-not (Test-Path $inicio)) { Write-Host 'Ollama no estaba en el inicio de Windows.'; return }
    Remove-Item $inicio
    Write-Host 'Listo: Ollama ya no se abrirá solo al iniciar Windows.'
}

switch ($Accion) {
    'subir' { Start-Ollama }
    'bajar' { Stop-Ollama }
    'estado' { Show-Estado }
    'quitar-inicio' { Remove-Inicio }
}
exit 0
