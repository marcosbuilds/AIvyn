$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$server = Get-ChildItem (Join-Path $root 'runtime\llama.cpp') -Filter 'llama-server.exe' -Recurse | Select-Object -First 1
$model = Get-ChildItem (Join-Path $root 'models\Qwen3.5-9B-Q4_K_M') -Filter '*.gguf' -File -Recurse | Select-Object -First 1
if (-not $server) { throw 'Runtime llama.cpp ausente. Execute scripts\install-local-ai.ps1.' }
if (-not $model) { throw 'Modelo Qwen ausente. Execute scripts\install-local-ai.ps1.' }
$stdout = Join-Path $root 'logs\qwen.out.log'
$stderr = Join-Path $root 'logs\qwen.err.log'
$arguments = "--model `"$($model.FullName)`" --alias `"bartowski/Qwen_Qwen3.5-9B-GGUF`" --host 127.0.0.1 --port 8000 --ctx-size 4096 --n-gpu-layers 0 --threads 8 --jinja"
$process = Start-Process -FilePath $server.FullName -ArgumentList $arguments -WorkingDirectory $root -RedirectStandardOutput $stdout -RedirectStandardError $stderr -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 2
if ($process.HasExited) {
    throw "O Windows encerrou o llama.cpp antes da inicialização (exit code $($process.ExitCode)). Consulte logs\qwen.err.log; não desative as proteções do Windows para contornar isso."
}
Write-Host "Servidor local Qwen3.5-9B iniciado (PID $($process.Id)); API em http://127.0.0.1:8000/v1."
Write-Host 'Execução CPU-first: ajuste --n-gpu-layers somente após medir RAM/VRAM.'

