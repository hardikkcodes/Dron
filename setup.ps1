<#
  Dron — one-time setup on Windows 10/11.

  Run from the project folder in PowerShell:
      powershell -ExecutionPolicy Bypass -File .\setup.ps1

  Options:
      -SkipPuzzles   don't download the Lichess puzzle database now (run later: see README)
      -NoAI          skip Ollama and the local AI model (Dron falls back to its built-in explainer)
#>
param([switch]$SkipPuzzles, [switch]$NoAI)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Have($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)." } }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

# ---------------------------------------------------------------- 1. tools
Step "Installing tools with winget (Python 3.12, Node.js LTS, Stockfish$(if (-not $NoAI) { ', Ollama' }))"
if (-not (Have winget)) {
  throw "winget not found. Install 'App Installer' from the Microsoft Store, then run this script again."
}
$packages = @("Python.Python.3.12", "OpenJS.NodeJS.LTS", "Stockfish.Stockfish")
if (-not $NoAI) { $packages += "Ollama.Ollama" }
foreach ($id in $packages) {
  Write-Host "  - $id"
  winget install -e --id $id   # already installed? winget says so and we carry on
}
Refresh-Path

if (-not (Have py)) { throw "Python launcher 'py' not found. Close this window, open a new PowerShell and run setup again." }
if (-not (Have npm.cmd)) { throw "Node.js not found. Close this window, open a new PowerShell and run setup again." }

# -------------------------------------------------------------- 2. backend
Step "Backend: Python environment and packages"
Push-Location backend
try {
  if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.12 -m venv .venv; Check "Creating the virtual environment" }
  .venv\Scripts\python -m pip install --upgrade pip --quiet; Check "Upgrading pip"
  .venv\Scripts\python -m pip install -r requirements.txt --quiet; Check "Installing Python packages"

  Step "Opening names (small download from Lichess, CC0)"
  .venv\Scripts\python -m scripts.import_openings; Check "Importing openings"

  if (-not $SkipPuzzles) {
    Step "Puzzle database (fast Lichess mirror, ~900 MB, usually 5-15 minutes; CC0)"
    .venv\Scripts\python -m scripts.import_puzzles; Check "Importing puzzles"
  }
} finally { Pop-Location }

# ------------------------------------------------------------- 3. frontend
Step "Frontend: packages and production build"
Push-Location frontend
try {
  npm.cmd install; Check "npm install"
  npm.cmd run build; Check "Building the website"
} finally { Pop-Location }

# -------------------------------------------------------------- 4. AI model
if (-not $NoAI) {
  Step "AI coach model qwen2.5:3b (~2 GB, runs locally and free)"
  if (Have ollama) {
    ollama pull qwen2.5:3b
    if ($LASTEXITCODE -ne 0) { Write-Warning "Model download failed - Dron still works; run 'ollama pull qwen2.5:3b' later." }
  } else {
    Write-Warning "Ollama isn't on PATH yet. Open a new PowerShell later and run: ollama pull qwen2.5:3b"
  }
}

Write-Host "`nAll set! Start Dron with:  .\start.ps1" -ForegroundColor Green
