$ErrorActionPreference = "Stop"

$backendRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$workspaceRoot = (Resolve-Path (Join-Path $backendRoot "..")).Path
$workspaceCandidate = (Resolve-Path (Join-Path $workspaceRoot "..\..")).Path
$repoRoot = if ((Test-Path (Join-Path $workspaceCandidate "products")) -and (Test-Path (Join-Path $workspaceCandidate "research"))) { $workspaceCandidate } else { $workspaceRoot }
$localRoot = Join-Path $repoRoot "local"
$sandboxDir = Join-Path $localRoot "data\local-test"
$pythonExe = Join-Path $localRoot "venvs\aivyn-backend\Scripts\python.exe"
$identityRoot = Join-Path (Split-Path -Parent $repoRoot) "itsaivyn-identity"
$identityClientFile = Join-Path $identityRoot "data\local-aivyn-client.json"

if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Ambiente local ausente. Execute app\scripts\bootstrap.ps1 antes de iniciar."
}
if (-not (Test-Path -LiteralPath $identityClientFile)) {
    throw "Provedor itsaivyn local ausente. Confira o checkout adjacente do projeto de identidade."
}
New-Item -ItemType Directory -Force -Path $sandboxDir | Out-Null

$env:AIVYN_ENV = "development"
$env:AIVYN_ALLOW_INSECURE_TURNSTILE = "true"
$env:AIVYN_TURNSTILE_SECRET_KEY = ""
$env:AIVYN_DATA_DIR = $sandboxDir
$env:AIVYN_LOCAL_DIR = $localRoot
$env:AIVYN_DB_PATH = Join-Path $sandboxDir "orbit.db"
$env:AIVYN_LOG_DIR = Join-Path $sandboxDir "logs"
$env:AIVYN_AGENT_TOKEN_PATH = Join-Path $sandboxDir "agent-token"
$env:AIVYN_FRONTEND_DIR = Join-Path $workspaceRoot "frontend"
$env:AIVYN_ALLOWED_ORIGINS = "http://127.0.0.1:4178,http://localhost:4178"
$env:AIVYN_ALLOWED_ORIGIN_REGEX = "^$"
$env:AIVYN_IDENTITY_OIDC_ISSUER = "http://127.0.0.1:4180"
$identityClient = Get-Content -LiteralPath $identityClientFile -Raw | ConvertFrom-Json
$env:AIVYN_IDENTITY_OIDC_CLIENT_ID = $identityClient.client_id
$env:AIVYN_IDENTITY_OIDC_CLIENT_SECRET = $identityClient.client_secret
$env:AIVYN_IDENTITY_OIDC_CALLBACK_URI = $identityClient.redirect_uri
$env:AIVYN_IDENTITY_OIDC_APP_URL = "http://127.0.0.1:4178"
$oidcSessionSecretPath = Join-Path $sandboxDir "oidc-session-secret"
if (-not (Test-Path -LiteralPath $oidcSessionSecretPath)) {
    $oidcSessionSecret = & $pythonExe -c "import secrets; print(secrets.token_urlsafe(48))"
    [System.IO.File]::WriteAllText($oidcSessionSecretPath, $oidcSessionSecret + "`n", [System.Text.UTF8Encoding]::new($false))
}
$env:AIVYN_IDENTITY_OIDC_SESSION_SECRET = (Get-Content -LiteralPath $oidcSessionSecretPath -Raw).Trim()
$env:ORBIT_HOST = "127.0.0.1"
$env:ORBIT_PORT = "4179"
$env:ORBIT_NVIDIA_API_KEY = ""

& $pythonExe (Join-Path $PSScriptRoot "create_local_test_admin.py")
Push-Location $backendRoot
try {
    & $pythonExe -m uvicorn gateway.main:app --app-dir $backendRoot --host 127.0.0.1 --port 4179
} finally {
    Pop-Location
}
