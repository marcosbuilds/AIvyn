$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "Execute app\scripts\bootstrap.ps1 primeiro." }
Push-Location $backend
try { & $python -m gateway.tls } finally { Pop-Location }

