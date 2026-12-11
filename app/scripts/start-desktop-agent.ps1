$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "Execute app\scripts\bootstrap.ps1 primeiro." }
Push-Location $workspace
try {
    $agentUrl = if ($env:ORBIT_AGENT_URL) { $env:ORBIT_AGENT_URL } else { 'wss://127.0.0.1:8765/ws/agent' }
    $arguments = @('-m', 'app.desktop_agent.agent', '--url', $agentUrl, '--token-file', 'backend/data/agent-token')
    $certificate = $env:ORBIT_AGENT_CERTIFICATE
    if (-not $certificate -and $agentUrl -match '^wss://(127\.0\.0\.1|localhost)(:|/)') {
        $certificate = 'backend/data/tls/orbit-local.crt'
    }
    if ($certificate -and (Test-Path (Join-Path $workspace $certificate))) { $arguments += @('--certificate', $certificate) }
    & $python @arguments
} finally { Pop-Location }

