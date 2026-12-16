$ErrorActionPreference = 'Stop'
$taskProjectRoot = Split-Path -Parent $PSScriptRoot
$taskGatePath = Join-Path $taskProjectRoot 'evaluation/quality_gate.json'
if (-not (Test-Path -LiteralPath $taskGatePath)) { throw 'Run the full holdout evaluation before starting the catalog.' }
$taskGate = Get-Content -LiteralPath $taskGatePath -Raw | ConvertFrom-Json
if (-not $taskGate.passed) { throw 'The measured quality gate has not passed. Catalog analysis was not started.' }
$taskSummaryPath = Join-Path $taskProjectRoot 'data/catalog_processing_summary.json'
if (Test-Path -LiteralPath $taskSummaryPath) {
    $taskPreviousRun = Get-Content -LiteralPath $taskSummaryPath -Raw | ConvertFrom-Json
    if ($taskPreviousRun.status -eq 'running' -and $taskPreviousRun.pid) {
        $taskExistingWorker = Get-CimInstance Win32_Process -Filter "ProcessId = $([int]$taskPreviousRun.pid)"
        $taskCatalogScript = Join-Path $taskProjectRoot 'etl/thesis_catalog.py'
        if ($taskExistingWorker.CommandLine -and $taskExistingWorker.CommandLine.IndexOf($taskCatalogScript, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
            Write-Output "Catalog worker is already running: PID $($taskPreviousRun.pid)."
            return
        }
    }
}
$taskPython = python -c 'import sys; print(sys.executable)'
if ($LASTEXITCODE -ne 0) { throw 'Python is unavailable' }
$env:PYTHONUTF8 = '1'
New-Item -ItemType Directory -Path 'D:/Ollama/catalog' -Force | Out-Null
Push-Location -LiteralPath $taskProjectRoot
try {
    & $taskPython 'etl/thesis_catalog.py' --build-queue
    if ($LASTEXITCODE -ne 0) { throw 'Catalog queue generation failed' }
    & $taskPython -c "import sys; sys.path.insert(0, 'etl'); from quality_gate import require_gate; require_gate('evaluation/quality_gate.json')"
    if ($LASTEXITCODE -ne 0) { throw 'Validation is stale; evaluate the current code/model before starting the catalog' }
} finally { Pop-Location }
$taskArguments = @('-u', ('"' + (Join-Path $taskProjectRoot 'etl/thesis_catalog.py') + '"'),
    '--records', ('"' + (Join-Path $taskProjectRoot 'data/catalog_queue.json') + '"'),
    '--gate', ('"' + $taskGatePath + '"'), '--store', 'D:/Ollama/catalog',
    '--output', ('"' + (Join-Path $taskProjectRoot 'data') + '"'))
$taskWorker = Start-Process -FilePath $taskPython -ArgumentList $taskArguments -WorkingDirectory $taskProjectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput 'D:/Ollama/catalog/worker.stdout.log' -RedirectStandardError 'D:/Ollama/catalog/worker.stderr.log'
$taskWorker.PriorityClass = 'BelowNormal'
Write-Output "Catalog worker started: PID $($taskWorker.Id). Progress: data/catalog_processing_summary.json"
