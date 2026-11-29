$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
}
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $py -m pip install -e '.[test]'
if ($LASTEXITCODE -ne 0) { throw 'pip failed' }
& $py -m pytest tests -q
if ($LASTEXITCODE -ne 0) { throw 'tests failed' }
& $py -m windows2mqtt.agent --probe
if ($LASTEXITCODE -ne 0) { throw 'probe failed' }
if (-not (Test-Path 'config.local.json')) {
    & $py -m windows2mqtt.agent --configure
    if ($LASTEXITCODE -ne 0) { throw 'configuration failed' }
}
Write-Host 'Start with: .\.venv\Scripts\python.exe -m windows2mqtt.agent'
