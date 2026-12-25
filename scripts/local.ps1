# Native development. Install approved Python 3.12, Node 24 and PostgreSQL separately.
param([Parameter(Mandatory)][ValidateSet('init','backend','frontend')][string]$Task)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
if ((Split-Path -Leaf $Root) -ne 'Career-Fair-Partner-Portal') { throw 'Wrong project root.' }
Set-Location -LiteralPath $Root
foreach ($relative in @('tmp', 'pip-cache', 'npm-cache', 'media', 'mail')) {
    New-Item -ItemType Directory -Path (Join-Path $Root ".local/$relative") -Force | Out-Null
}
$env:TEMP = Join-Path $Root '.local/tmp'
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = Join-Path $Root '.local/pip-cache'
$env:npm_config_cache = Join-Path $Root '.local/npm-cache'
$env:PYTHONDONTWRITEBYTECODE = '1'
$python = Join-Path $Root '.local/venv/Scripts/python.exe'
function Check-Exit([string]$Action) {
    if ($LASTEXITCODE -ne 0) { throw "$Action exited with code $LASTEXITCODE." }
}
if ($Task -eq 'init') {
    py -3.12 scripts/init-env.py
    Check-Exit 'Environment setup'
    py -3.12 -m venv .local/venv
    Check-Exit 'Python venv'
    & $python -m pip install -r backend/requirements.txt
    Check-Exit 'Python dependencies'
    npm.cmd --prefix frontend ci --no-audit --no-fund
    Check-Exit 'Frontend dependencies'
    return
}
foreach ($line in Get-Content -LiteralPath (Join-Path $Root '.env')) {
    if ($line -match '^((?:PORTAL_ENV|PORTAL_MODE|PORTAL_ORIGIN|DJANGO_SECRET_KEY|DEMO_ADMIN_PASSWORD|PGHOST|PGPORT|PGDATABASE|PGUSER|PGPASSWORD|PGSSLMODE|EMAIL_[A-Z_]+|ENTRA_[A-Z_]+))=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
if ($env:PORTAL_ENV -ne 'local' -or $env:PGHOST -ne '127.0.0.1' -or $env:PGDATABASE -ne 'career') {
    throw 'This script only starts the dedicated career database on loopback in local mode.'
}
$env:UPLOAD_TMP_DIR = Join-Path $Root '.local/tmp'
if ($env:PORTAL_MODE -eq 'demo') { $env:EMAIL_HOST = '' }
if ($Task -eq 'backend') {
    Set-Location -LiteralPath (Join-Path $Root 'backend')
    & $python manage.py migrate --noinput
    Check-Exit 'Database migrations'
    if ($env:PORTAL_MODE -eq 'demo') {
        & $python manage.py seed_demo
        Check-Exit 'Fictional seed'
    }
    & $python manage.py runserver 127.0.0.1:8000 --noreload
    Check-Exit 'Django'
} else {
    npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --strictPort
    Check-Exit 'Vite'
}
