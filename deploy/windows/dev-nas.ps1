<#
.SYNOPSIS
  Run the backend (or any manage.py command) against the real NAS media, read-only.

.DESCRIPTION
  backend/.env keeps the demo media, so everything else (tests, Claude's sessions, the default
  launch config) never touches the NAS. This script mounts the NAS if needed (nas-mount.ps1),
  then sets the NAS paths and a separate database for this process only and runs manage.py.
  Environment variables set here win over backend/.env (python-dotenv does not override them).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File deploy\windows\dev-nas.ps1                  # runserver
  powershell -ExecutionPolicy Bypass -File deploy\windows\dev-nas.ps1 scan_library --dry-run
  Every argument goes to manage.py untouched. There is deliberately no param() block: PowerShell
  binds script parameters by position, so `scan_library` was taken as the distribution name, and
  an advanced script would also swallow manage.py flags such as -v as its own common parameters.
#>
$Distro = 'Ubuntu'
$MountName = 'cinematech-nas'
$ManageArgs = @($args)

$ErrorActionPreference = 'Stop'
$backend = Resolve-Path (Join-Path $PSScriptRoot '..\..\backend')

& (Join-Path $PSScriptRoot 'nas-mount.ps1') -Distro $Distro -MountName $MountName

$root = "//wsl.localhost/$Distro/mnt/wsl/$MountName"
$env:MEDIA_MOVIES_DIR = "$root/movies"
$env:MEDIA_SERIES_DIR = "$root/series"
$env:DATABASE_PATH = Join-Path $backend 'db.nas.sqlite3'

if ($ManageArgs.Count -eq 0) { $ManageArgs = @('runserver', '127.0.0.1:8000') }
$python = Join-Path $backend '.venv\Scripts\python.exe'
$manage = Join-Path $backend 'manage.py'
if (-not (Test-Path $env:DATABASE_PATH)) { & $python $manage migrate }
Write-Host "NAS mode: $($ManageArgs -join ' ')  (database: $env:DATABASE_PATH)"
& $python $manage @ManageArgs
exit $LASTEXITCODE
