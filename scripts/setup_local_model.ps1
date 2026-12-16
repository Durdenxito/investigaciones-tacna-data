$ErrorActionPreference = 'Stop'
$taskOllamaRoot = 'D:\Ollama'
$taskModelConfig = Get-Content -LiteralPath (Join-Path $PSScriptRoot '../etl/local_model.json') -Raw | ConvertFrom-Json
if (-not (Test-Path -LiteralPath 'D:\')) { throw 'Drive D: is required for this local model setup.' }
New-Item -ItemType Directory -Path "$taskOllamaRoot\models" -Force | Out-Null
$env:OLLAMA_MODELS = "$taskOllamaRoot\models"
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_HOST = '127.0.0.1:11434'
[Environment]::SetEnvironmentVariable('OLLAMA_MODELS', $env:OLLAMA_MODELS, 'User')
[Environment]::SetEnvironmentVariable('OLLAMA_NO_CLOUD', '1', 'User')
$taskOllamaExe = "$taskOllamaRoot\app\ollama.exe"
if (-not (Test-Path -LiteralPath $taskOllamaExe)) {
    & winget install --id Ollama.Ollama --exact --silent --scope user --location "$taskOllamaRoot\app" --accept-package-agreements --accept-source-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) { throw 'Ollama installation failed.' }
}
if (-not (Test-Path -LiteralPath $taskOllamaExe)) { throw "Expected Ollama at $taskOllamaExe" }
$taskRunning = Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('ollama.exe', 'ollama app.exe') }
# Restart only this setup's D: installation so its server inherits the D: model directory.
foreach ($taskProcess in $taskRunning) {
    if ($taskProcess.ExecutablePath -and $taskProcess.ExecutablePath.StartsWith("$taskOllamaRoot\app\", [StringComparison]::OrdinalIgnoreCase)) {
        Stop-Process -Id $taskProcess.ProcessId -ErrorAction SilentlyContinue
    } else {
        throw 'Another Ollama installation is running. Close it before using this D: setup.'
    }
}
Start-Process -FilePath $taskOllamaExe -ArgumentList 'serve' -WindowStyle Hidden -RedirectStandardOutput "$taskOllamaRoot\server.stdout.log" -RedirectStandardError "$taskOllamaRoot\server.stderr.log" | Out-Null
$taskReady = $false
for ($taskAttempt = 0; $taskAttempt -lt 30; $taskAttempt++) {
    try {
        $null = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 2
        $taskReady = $true
        break
    } catch { Start-Sleep -Seconds 1 }
}
if (-not $taskReady) { throw 'Ollama did not start; check D:\Ollama\server.stderr.log' }
foreach ($taskModelName in @($taskModelConfig.model, $taskModelConfig.application_model, $taskModelConfig.embedding_model) | Select-Object -Unique) {
    if ($taskModelName) {
        & $taskOllamaExe pull $taskModelName
        if ($LASTEXITCODE -ne 0) { throw 'Model download failed; rerun this script to resume.' }
    }
}
& $taskOllamaExe list
Write-Output "Local model ready. Models directory: $env:OLLAMA_MODELS"
