$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$workspaceCandidate = (Resolve-Path (Join-Path $workspace '..\..')).Path
$repoRoot = if ((Test-Path (Join-Path $workspaceCandidate 'products')) -and (Test-Path (Join-Path $workspaceCandidate 'research'))) { $workspaceCandidate } else { $workspace }
$local = Join-Path $repoRoot 'local'
$python = Join-Path $local 'venvs\aivyn-backend\Scripts\python.exe'
$cache = Join-Path $local 'cache'
$tmp = Join-Path $local 'tmp'
$modelDir = Join-Path $local 'models\Qwen3.5-9B-Q4_K_M'
$runtimeDir = Join-Path $local 'runtime\llama.cpp'
New-Item -ItemType Directory -Force -Path $cache, $tmp, $modelDir, $runtimeDir | Out-Null
if (-not (Test-Path $python)) { throw "Execute scripts\bootstrap.ps1 primeiro." }

$env:PIP_CACHE_DIR = Join-Path $cache 'pip'
$env:HF_HOME = Join-Path $cache 'huggingface'
$env:TEMP = $tmp
$env:TMP = $tmp
if (-not (Test-Path (Join-Path $local 'venvs\aivyn-backend\Lib\site-packages\huggingface_hub'))) { & $python -m pip install --disable-pip-version-check huggingface_hub }

$releases = Invoke-RestMethod -Headers @{ 'User-Agent' = 'ORBIT-local-installer' } -Uri 'https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=20'
$release = $releases | Where-Object { $_.assets | Where-Object { $_.name -match 'win.*x64.*\.zip$' } } | Select-Object -First 1
$asset = $release.assets | Where-Object { $_.name -match 'win.*vulkan.*x64.*\.zip$' } | Select-Object -First 1
if (-not $asset) { $asset = $release.assets | Where-Object { $_.name -match 'win.*x64.*\.zip$' -and $_.name -notmatch 'cuda|arm' } | Select-Object -First 1 }
if (-not $asset) { throw 'Não encontrei um runtime Windows x64 do llama.cpp.' }
$zip = Join-Path $local "runtime\$($asset.name)"
if (-not (Test-Path $runtimeDir -PathType Container) -or -not (Get-ChildItem $runtimeDir -Filter 'llama-server.exe' -Recurse -ErrorAction SilentlyContinue)) {
    Write-Host "Baixando runtime llama.cpp $($release.tag_name) para D:..."
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip
    Expand-Archive -LiteralPath $zip -DestinationPath $runtimeDir -Force
}
Set-Content -Path (Join-Path $local 'runtime\llama.cpp-version.txt') -Value "$($release.tag_name) / $($asset.name)"

$model = Join-Path $modelDir 'Qwen_Qwen3.5-9B-Q4_K_M.gguf'
if (-not (Test-Path $model)) {
    Write-Host 'Baixando quantização Q4_K_M do Qwen3.5-9B (aprox. 6.17 GB) para D:...'
    & $python (Join-Path $PSScriptRoot 'download_qwen.py')
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao baixar o modelo GGUF.' }
}
if ((Get-Item $model).Length -lt 5000000000) { throw 'O arquivo do modelo parece incompleto.' }
Write-Host "Qwen3.5-9B pronto: $model"

