$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$venv = Join-Path $root '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
$cache = Join-Path $root '.cache'
$tmp = Join-Path $root '.tmp'
New-Item -ItemType Directory -Force -Path $cache, $tmp | Out-Null
$env:PIP_CACHE_DIR = Join-Path $cache 'pip'
$env:HF_HOME = Join-Path $cache 'huggingface'
$env:TRANSFORMERS_CACHE = Join-Path $cache 'transformers'
$env:TEMP = $tmp
$env:TMP = $tmp

if (-not (Test-Path $python)) {
    Write-Host "Criando ambiente Python no workspace: $venv"
    python -m venv $venv
}

& $python -m pip install --disable-pip-version-check --upgrade pip
& $python -m pip install --disable-pip-version-check -r (Join-Path $backend 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependências no workspace." }
Write-Host "Dependências instaladas em $venv (cache em $cache)."

