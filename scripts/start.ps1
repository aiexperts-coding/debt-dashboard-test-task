$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
$database = Join-Path $projectRoot "backend\debt_dashboard.db"
$nodeModules = Join-Path $projectRoot "frontend\node_modules"

if (-not (Test-Path -LiteralPath $venvPython) -or
    -not (Test-Path -LiteralPath $database) -or
    -not (Test-Path -LiteralPath $nodeModules)) {
    & (Join-Path $PSScriptRoot "setup.ps1")
}

$backend = Start-Process `
    -FilePath $venvPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $projectRoot `
    -WindowStyle Hidden `
    -PassThru

try {
    Write-Host "Backend:  http://localhost:8000/docs" -ForegroundColor Cyan
    Write-Host "Dashboard: http://localhost:5173" -ForegroundColor Cyan
    Write-Host "Press Ctrl+C to stop both services." -ForegroundColor DarkGray
    npm --prefix (Join-Path $projectRoot "frontend") run dev
}
finally {
    if (-not $backend.HasExited) {
        Stop-Process -Id $backend.Id -Force
    }
}
