param(
  [switch]$NoStartBrowser
)

$Host.UI.RawUI.WindowTitle = 'AIvyn Brain Lab - NVIDIA'

$workspaceRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonCandidates = @(
  (Join-Path $workspaceRoot 'backend\.venv\Scripts\python.exe'),
  (Join-Path $workspaceRoot 'local\runtime\vyncore-training-venv\Scripts\python.exe')
)
$pythonPath = $pythonCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ([string]::IsNullOrWhiteSpace($pythonPath)) {
  throw 'O ambiente Python local do Brain não foi encontrado.'
}

$brainPath = Join-Path $workspaceRoot 'brain'
$oldPythonPath = $env:PYTHONPATH
try {
  $env:PYTHONPATH = if ([string]::IsNullOrWhiteSpace($oldPythonPath)) { $brainPath } else { "$brainPath;$oldPythonPath" }
  Set-Location -LiteralPath $brainPath
  if ($NoStartBrowser) {
    & $pythonPath -m lab.terminal --no-start-browser
  } else {
    & $pythonPath -m lab.terminal
  }
  if ($LASTEXITCODE -ne 0) {
    throw "O terminal de laboratório encerrou com código $LASTEXITCODE."
  }
} finally {
  $env:PYTHONPATH = $oldPythonPath
}
