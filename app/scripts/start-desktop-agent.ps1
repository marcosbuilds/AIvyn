$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$workspaceCandidate = (Resolve-Path (Join-Path $workspace '..\..')).Path
$repoRoot = if ((Test-Path (Join-Path $workspaceCandidate 'products')) -and (Test-Path (Join-Path $workspaceCandidate 'research'))) { $workspaceCandidate } else { $workspace }
$local = Join-Path $repoRoot 'local'
$python = Join-Path $local 'venvs\aivyn-backend\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "Execute app\scripts\bootstrap.ps1 primeiro." }
Push-Location $workspace
try {
    $agentUrl = if ($env:ORBIT_AGENT_URL) { $env:ORBIT_AGENT_URL } else { 'wss://127.0.0.1:8765/ws/agent' }
    $tokenFile = Join-Path $local 'data\agent-token'
    $arguments = @('-m', 'app.agent.agent', '--url', $agentUrl, '--token-file', $tokenFile)
    $certificate = $env:ORBIT_AGENT_CERTIFICATE
    if (-not $certificate -and $agentUrl -match '^wss://(127\.0\.0\.1|localhost)(:|/)') {
        $certificate = Join-Path $local 'data\tls\orbit-local.crt'
    }
    if ($certificate -and (Test-Path -LiteralPath $certificate)) { $arguments += @('--certificate', $certificate) }
    & $python @arguments
} finally { Pop-Location }

