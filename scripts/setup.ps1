$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    python -m venv (Join-Path $projectRoot ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Python virtual environment creation failed." }
}

& $venvPython -m pip install --disable-pip-version-check -e "$projectRoot\backend[dev]"
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }

npm --prefix (Join-Path $projectRoot "frontend") ci
if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed." }

Push-Location $projectRoot
try {
    & $venvPython -m alembic -c backend/alembic.ini upgrade head
    if ($LASTEXITCODE -ne 0) { throw "Database migration failed." }

    & $venvPython -m app.bootstrap
    if ($LASTEXITCODE -ne 0) { throw "XLSX import and demo-history bootstrap failed." }
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "Setup complete: SQLite migrated, 946 real facts imported, demo history prepared." -ForegroundColor Green
