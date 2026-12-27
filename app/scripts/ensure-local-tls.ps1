$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$workspaceCandidate = (Resolve-Path (Join-Path $workspace '..\..')).Path
$repoRoot = if ((Test-Path (Join-Path $workspaceCandidate 'products')) -and (Test-Path (Join-Path $workspaceCandidate 'research'))) { $workspaceCandidate } else { $workspace }
$python = Join-Path $repoRoot 'local\venvs\aivyn-backend\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "Execute app\scripts\bootstrap.ps1 primeiro." }
Push-Location $backend
try { & $python -m gateway.tls } finally { Pop-Location }
