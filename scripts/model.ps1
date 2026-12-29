# Controls Ollama on Windows: .\model start | stop | status | no-autostart
param(
    [ValidateSet('start', 'stop', 'status', 'no-autostart')]
    [string]$Action = 'status'
)

$folder = Join-Path $env:LOCALAPPDATA 'Programs\Ollama'
$program = Join-Path $folder 'ollama.exe'
$autostart = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup\Ollama.lnk'
$url = 'http://127.0.0.1:11434'
$maxWait = 120

function Get-OllamaProcess {
    Get-CimInstance Win32_Process | Where-Object {
        $_.ExecutablePath -and $_.ExecutablePath.StartsWith("$folder\", [StringComparison]::OrdinalIgnoreCase)
    }
}

function Test-OllamaReady {
    try { $null = Invoke-RestMethod "$url/api/version" -TimeoutSec 3; return $true } catch { return $false }
}

function Show-Status {
    $processes = @(Get-OllamaProcess)
    if (-not $processes) {
        Write-Host 'Ollama is STOPPED.'
    } elseif (-not (Test-OllamaReady)) {
        Write-Host 'Ollama is open, but it is not answering yet.'
    } else {
        $mb = [int](($processes | Measure-Object WorkingSetSize -Sum).Sum / 1MB)
        Write-Host "Ollama is RUNNING and uses $mb MB of memory."
        $loaded = @((Invoke-RestMethod "$url/api/ps" -TimeoutSec 5).models)
        if ($loaded) { Write-Host "Loaded models: $($loaded.name -join ', ')" }
        else { Write-Host 'No models are loaded.' }
    }
    if (Test-Path $autostart) {
        Write-Host 'Notice: Ollama opens by itself when Windows starts. To avoid it: .\model no-autostart'
    }
}

function Start-Ollama {
    if (-not (Test-Path $program)) {
        Write-Host "Ollama not found in $folder. Install it from https://ollama.com/download"
        exit 1
    }
    if (Test-OllamaReady) { Write-Host 'Ollama was already running.'; return }
    if (-not (Get-OllamaProcess)) {
        Start-Process $program -ArgumentList 'serve' -WindowStyle Hidden
    }
    Write-Host 'Starting Ollama (the first time may take a minute)...'
    $limit = (Get-Date).AddSeconds($maxWait)
    while ((Get-Date) -lt $limit) {
        if (Test-OllamaReady) { Write-Host 'Ready: Ollama is RUNNING.'; return }
        Start-Sleep -Milliseconds 500
    }
    Write-Host "Ollama did not answer in $maxWait seconds. Try: .\model stop, and then: .\model start"
    exit 1
}

function Stop-Ollama {
    $processes = @(Get-OllamaProcess)
    if (-not $processes) { Write-Host 'Ollama was already stopped.'; return }
    # The tray application goes first, because it can open the server again.
    $processes | Sort-Object { $_.Name -ne 'ollama app.exe' } | ForEach-Object {
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
    for ($i = 0; $i -lt 20 -and (Get-OllamaProcess); $i++) { Start-Sleep -Milliseconds 250 }
    if (Get-OllamaProcess) { Write-Host 'Some Ollama process is still open. Repeat: .\model stop'; exit 1 }
    Write-Host 'Done: Ollama is STOPPED and its memory has been freed.'
}

function Remove-Autostart {
    if (-not (Test-Path $autostart)) { Write-Host 'Ollama was not set to start with Windows.'; return }
    Remove-Item $autostart
    Write-Host 'Done: Ollama will no longer open by itself when Windows starts.'
}

switch ($Action) {
    'start' { Start-Ollama }
    'stop' { Stop-Ollama }
    'status' { Show-Status }
    'no-autostart' { Remove-Autostart }
}
exit 0
