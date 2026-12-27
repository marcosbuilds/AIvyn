$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$workspaceCandidate = (Resolve-Path (Join-Path $workspace '..\..')).Path
$repoRoot = if ((Test-Path (Join-Path $workspaceCandidate 'products')) -and (Test-Path (Join-Path $workspaceCandidate 'research'))) { $workspaceCandidate } else { $workspace }
$local = Join-Path $repoRoot 'local'
$python = Join-Path $local 'venvs\aivyn-backend\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "Execute app\scripts\bootstrap.ps1 primeiro." }

Push-Location $backend
try {
    & $python -m gateway.tls | Out-Host
    & $python -c "from gateway.config import ensure_agent_token; ensure_agent_token()"
    & (Join-Path $PSScriptRoot 'secure-local-files.ps1')
    $wifiProfile = Get-NetConnectionProfile -InterfaceAlias 'Wi-Fi' -ErrorAction Stop | Select-Object -First 1
    if (-not $wifiProfile -or $wifiProfile.NetworkCategory -ne 'Private') {
        throw "A rede Wi-Fi precisa estar como Private antes de expor o gateway local. Perfil atual: $($wifiProfile.NetworkCategory)"
    }
    $ruleName = 'ORBIT Local Gateway (LAN)'
    $rule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
    if (-not $rule) {
        try {
            New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8765 -Profile Private -RemoteAddress LocalSubnet -ErrorAction Stop | Out-Null
        } catch {
            throw "Não foi possível criar a regra de firewall restrita à LAN: $($_.Exception.Message)"
        }
    }
    $rule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction Stop
    $portFilter = $rule | Get-NetFirewallPortFilter
    if ($rule.Enabled -ne 'True' -or $rule.Action -ne 'Allow' -or $portFilter.LocalPort -notcontains '8765') {
        throw 'A regra ORBIT Local Gateway (LAN) não tem os parâmetros esperados.'
    }
    $existing = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
    if ($existing) {
        Write-Host "Regra de firewall privada confirmada; ORBIT gateway já está ouvindo na porta 8765 (PID $($existing[0].OwningProcess))."
        return
    }
    $logs = Join-Path $local 'logs'
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    $stdout = Join-Path $logs 'gateway.out.log'
    $stderr = Join-Path $logs 'gateway.err.log'
    $key = Join-Path $local 'data\tls\orbit-local.key'
    $cert = Join-Path $local 'data\tls\orbit-local.crt'
    $arguments = "-m uvicorn gateway.main:app --host 0.0.0.0 --port 8765 --ssl-keyfile `"$key`" --ssl-certfile `"$cert`" --no-access-log"
    Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $backend -RedirectStandardOutput $stdout -RedirectStandardError $stderr -WindowStyle Hidden
    Write-Host 'Regra de firewall privada confirmada para a porta 8765.'
    Write-Host 'ORBIT gateway iniciado em HTTPS/WSS na porta 8765.'
    Write-Host 'Execute products\aivyn\app\scripts\network-info.ps1 para obter o endereço do celular.'
} finally { Pop-Location }

