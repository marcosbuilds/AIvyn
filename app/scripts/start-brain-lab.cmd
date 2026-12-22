@echo off
setlocal
title AIvyn Brain Lab - NVIDIA

for %%I in ("%~dp0..\..") do set "WORKSPACE_ROOT=%%~fI"
set "PYTHON_PATH=%WORKSPACE_ROOT%\backend\.venv\Scripts\python.exe"
if not exist "%PYTHON_PATH%" (
  echo O ambiente Python do Brain nao foi encontrado em backend\.venv.
  exit /b 1
)

set "PYTHONPATH=%WORKSPACE_ROOT%\brain;%PYTHONPATH%"
pushd "%WORKSPACE_ROOT%\brain"
"%PYTHON_PATH%" -m lab.terminal %*
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%
