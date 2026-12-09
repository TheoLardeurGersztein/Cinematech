<#
.SYNOPSIS
  Mount the NAS disk (Linux ext4) READ-ONLY in WSL2, so the Windows dev setup can read the media.

.DESCRIPTION
  Dual-boot setup: the Ubuntu server uses this disk for /var/www/media. From Windows it is attached
  to the WSL2 virtual machine and mounted with "ro,noload":
    - ro     : read-only mount
    - noload : do not replay the ext4 journal (plain "ro" may still write to the disk to replay it)
  The block device is then also locked read-only in the Linux kernel (blockdev --setro).

  Result, readable from Windows:  \\wsl.localhost\<Distro>\mnt\wsl\cinematech-nas\{movies,series}

  Attaching a disk to WSL needs administrator rights: the script asks for them (UAC) only for that
  step. Run it again after every Windows restart. Safe to run several times.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File deploy\windows\nas-mount.ps1
#>
param(
    # Disk model as shown by Get-Disk (wildcards allowed)
    [string]$DiskName = 'WDC WD40EFPX*',
    [string]$Distro = 'Ubuntu',
    [string]$MountName = 'cinematech-nas',
    # Internal: set when the script relaunches itself elevated
    [string]$ElevatedDrive = '',
    [string]$ElevatedLog = ''
)

$ErrorActionPreference = 'Stop'
$env:WSL_UTF8 = '1'

# --- Elevated part: only the "wsl --mount" call -------------------------------------------------
if ($ElevatedDrive) {
    "start $(Get-Date -Format s)" | Out-File -FilePath $ElevatedLog -Encoding utf8
    # The disk may already be attached (bare, or mounted with other options): detach it first.
    & wsl.exe --unmount $ElevatedDrive *>&1 | Out-File -FilePath $ElevatedLog -Append -Encoding utf8
    & wsl.exe --mount $ElevatedDrive --type ext4 --options 'ro,noload' --name $MountName *>&1 |
        Out-File -FilePath $ElevatedLog -Append -Encoding utf8
    "exit=$LASTEXITCODE" | Out-File -FilePath $ElevatedLog -Append -Encoding utf8
    exit $LASTEXITCODE
}

$mountPoint = "/mnt/wsl/$MountName"
$windowsRoot = "\\wsl.localhost\$Distro\mnt\wsl\$MountName"

function Get-NasMount {
    # Prints "SOURCE OPTIONS" when mounted, nothing otherwise
    $out = & wsl.exe -d $Distro -u root -- findmnt -n -o SOURCE,OPTIONS $mountPoint 2>$null
    if ($LASTEXITCODE -eq 0 -and $out) { return ($out | Select-Object -First 1).Trim() }
    return $null
}

$disk = Get-Disk | Where-Object { $_.FriendlyName -like $DiskName }
if (-not $disk) { throw "No disk matching '$DiskName'. Check with: Get-Disk" }
if (@($disk).Count -gt 1) { throw "Several disks match '$DiskName'. Use a more precise -DiskName." }
$drive = "\\.\PHYSICALDRIVE$($disk.Number)"

$mounted = Get-NasMount
if ($mounted -and ($mounted -split '\s+')[1] -notmatch '(^|,)ro(,|$)') {
    throw "$mountPoint is mounted READ-WRITE ($mounted). Run nas-unmount.ps1 first."
}

if (-not $mounted) {
    Write-Host "Attaching $drive ($($disk.FriendlyName)) to WSL, read-only. Accept the administrator prompt."
    $log = Join-Path $env:TEMP 'cinematech-nas-mount.log'
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
                 '-MountName', $MountName, '-ElevatedDrive', $drive, '-ElevatedLog', "`"$log`"")
    try {
        Start-Process powershell.exe -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList $argList
    } catch {
        throw "Administrator prompt refused or closed: nothing was mounted."
    }
    if (Test-Path $log) { Get-Content $log -Encoding UTF8 | Where-Object { $_ -and $_ -notmatch '^start ' } | Write-Host }
    $mounted = Get-NasMount
    if (-not $mounted) { throw "Mount failed: see the messages above." }
}

$source, $options = $mounted -split '\s+', 2
if ($options -notmatch '(^|,)ro(,|$)') { throw "$mountPoint is not read-only ($options): stopping." }

# Second lock, in the kernel: the block device itself refuses writes.
& wsl.exe -d $Distro -u root -- blockdev --setro $source
$deviceRo = (& wsl.exe -d $Distro -u root -- blockdev --getro $source | Select-Object -First 1).Trim()

Write-Host ""
Write-Host "NAS mounted read-only: $source -> $mountPoint ($options, device ro=$deviceRo)"
Write-Host "  Movies : $windowsRoot\movies"
Write-Host "  Series : $windowsRoot\series"
