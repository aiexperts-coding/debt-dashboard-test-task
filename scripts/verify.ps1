$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    & (Join-Path $PSScriptRoot "setup.ps1")
}

& $venvPython -m pytest (Join-Path $projectRoot "backend\tests") -q
if ($LASTEXITCODE -ne 0) { throw "Backend tests failed." }

npm --prefix (Join-Path $projectRoot "frontend") test -- --run
if ($LASTEXITCODE -ne 0) { throw "Frontend tests failed." }

npm --prefix (Join-Path $projectRoot "frontend") run build
if ($LASTEXITCODE -ne 0) { throw "Frontend production build failed." }

Write-Host "All automated checks passed." -ForegroundColor Green
