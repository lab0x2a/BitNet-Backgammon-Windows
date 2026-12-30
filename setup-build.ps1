# Recreate Python launchers in place when a Windows checkout changes location.
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
$previousPythonDir=$env:UV_PYTHON_INSTALL_DIR
try {
    $env:UV_PYTHON_INSTALL_DIR=Join-Path $PSScriptRoot '.build/python'
    $uv=if (Test-Path -LiteralPath '.build/uv.exe') { '.\.build\uv.exe' } else { 'uv' }
    & $uv venv --managed-python --relocatable --allow-existing .build/.venv --python 3.12.11
    if ($LASTEXITCODE) { throw 'Python setup failed' }
    & $uv pip install --link-mode copy --reinstall --python .build/.venv/Scripts/python.exe pyinstaller==6.22.3 cmake==3.31.6 ninja==1.13.2
    if ($LASTEXITCODE) { throw 'Build tool installation failed' }
} finally {
    $env:UV_PYTHON_INSTALL_DIR=$previousPythonDir
    Pop-Location
}
