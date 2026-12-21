param([string]$PythonCommand = 'py')
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    & $PythonCommand -m venv (Join-Path $PSScriptRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the local Python environment.' }
}
$requirements = Join-Path $PSScriptRoot 'requirements.txt'
& $python -m pip install -r $requirements
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
Write-Host 'Local environment ready. Run: .\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration'
