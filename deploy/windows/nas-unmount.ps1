<#
.SYNOPSIS
  Detach the NAS disk from WSL2 (counterpart of nas-mount.ps1). Needs administrator rights (UAC).
  Optional: Windows detaches it anyway on shutdown or restart.
#>
param(
    [string]$DiskName = 'WDC WD40EFPX*',
    [string]$ElevatedDrive = ''
)

$ErrorActionPreference = 'Stop'
$env:WSL_UTF8 = '1'

if ($ElevatedDrive) {
    & wsl.exe --unmount $ElevatedDrive
    exit $LASTEXITCODE
}

$disk = Get-Disk | Where-Object { $_.FriendlyName -like $DiskName }
if (@($disk).Count -ne 1) { throw "Expected exactly one disk matching '$DiskName'. Check with: Get-Disk" }
$drive = "\\.\PHYSICALDRIVE$($disk.Number)"

Write-Host "Detaching $drive from WSL. Accept the administrator prompt."
$argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-ElevatedDrive', $drive)
try {
    $p = Start-Process powershell.exe -Verb RunAs -Wait -PassThru -WindowStyle Hidden -ArgumentList $argList
} catch {
    throw "Administrator prompt refused or closed: nothing was changed."
}
if ($p.ExitCode -eq 0) { Write-Host "NAS detached." } else { Write-Host "wsl --unmount returned $($p.ExitCode) (disk was probably not attached)." }
