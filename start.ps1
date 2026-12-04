<#
  Start Dron on Windows.

      .\start.ps1          one server on http://127.0.0.1:8000 (builds the site first if needed)
      .\start.ps1 -Dev     developer mode: auto-reloading backend + Vite on http://127.0.0.1:5173
#>
param([switch]$Dev)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Not set up yet - run .\setup.ps1 first." }

if ($Dev) {
  Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot\backend'; .venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload"
  Set-Location frontend
  npm.cmd run dev -- --host 127.0.0.1 --open
  exit
}

$built = Get-Item frontend\dist\index.html -ErrorAction SilentlyContinue
$newest = Get-ChildItem frontend\src, frontend\index.html -Recurse -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $built -or $newest.LastWriteTime -gt $built.LastWriteTime) {
  Write-Host "Building the website..." -ForegroundColor Cyan
  Push-Location frontend
  npm.cmd run build
  Pop-Location
}

Write-Host "Dron is starting on http://127.0.0.1:8000  (Ctrl+C to stop)" -ForegroundColor Green
Start-Job { Start-Sleep 4; Start-Process "http://127.0.0.1:8000" } | Out-Null
& $py -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
