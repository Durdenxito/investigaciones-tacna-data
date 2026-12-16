$ErrorActionPreference = 'Stop'
$taskOcrRoot = 'D:\Ollama\ocr'
python -m pip install -r (Join-Path $PSScriptRoot '../requirements-analysis.txt')
if ($LASTEXITCODE -ne 0) { throw 'PDF rendering dependencies could not be installed' }
New-Item -ItemType Directory -Path "$taskOcrRoot\tessdata" -Force | Out-Null
python -m pip install --only-binary=:all: --no-deps --target "$taskOcrRoot\python" tesserocr==2.13.0
if ($LASTEXITCODE -ne 0) { throw 'Local OCR installation failed' }
foreach ($taskLanguage in @('spa', 'eng')) {
    $taskLanguagePath = "$taskOcrRoot\tessdata\$taskLanguage.traineddata"
    if (-not (Test-Path -LiteralPath $taskLanguagePath)) {
        Invoke-WebRequest -Uri "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/$taskLanguage.traineddata" -OutFile $taskLanguagePath
    }
}
Write-Output 'Spanish OCR and its language models are stored on D:.'
