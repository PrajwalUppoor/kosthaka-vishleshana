# Starts Jyotish on this computer and opens it in the browser. The first run also installs and builds it.
param([int]$Port = 8300, [switch]$Rebuild)
$ErrorActionPreference = 'Stop'
$server = Join-Path $PSScriptRoot 'server'
$web = Join-Path $PSScriptRoot 'web'
$python = Join-Path $server '.venv\Scripts\python.exe'
$url = "http://127.0.0.1:$Port"

function Assert-Success([string]$Step) { if ($LASTEXITCODE -ne 0) { throw "$Step failed. See the messages above." } }

if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "Something is already running on port $Port. Opening $url."
    Write-Host "If that is not Jyotish, run: .\start.ps1 -Port 8301"
    Start-Process $url
    return
}
if (-not (Test-Path $python)) {
    py -3 -m venv (Join-Path $server '.venv'); Assert-Success 'Creating the Python environment'
    & $python -m pip install -r (Join-Path $server 'requirements.txt'); Assert-Success 'Installing Python packages'
}
& $python -c "import sys, importlib.util as u; sys.exit(u.find_spec('zen') is None)"
if ($LASTEXITCODE -ne 0) {  # set up before the Ask page needed this package
    & $python -m pip install -r (Join-Path $server 'requirements.txt'); Assert-Success 'Installing Python packages'
}
if ($Rebuild -or -not (Test-Path (Join-Path $web 'dist\index.html'))) {
    Push-Location $web
    try {
        if (-not (Test-Path 'node_modules')) { npm ci; Assert-Success 'Installing web packages' }
        npm run build; Assert-Success 'Building the interface'
    } finally { Pop-Location }
}
Write-Host "Jyotish is at $url. Press Ctrl+C here to stop it."
Start-Job { param($u) Start-Sleep 2; Start-Process $u } -ArgumentList $url | Out-Null
Push-Location $server
try { & $python -m jyotish $Port } finally { Pop-Location }
